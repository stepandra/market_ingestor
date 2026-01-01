
# ТЕХНИЧЕСКОЕ ЗАДАНИЕ: MARKET-INGESTOR

## 1. ОБЩИЕ СВЕДЕНИЯ
**Наименование проекта:** `market-ingestor`
**Тип ПО:** Высокопроизводительный сервис сбора биржевых данных (System Daemon).
**Назначение:** Агрегация рыночных данных (L2 Orderbooks, Trades) с DEX и Prediction Markets в реальном времени с минимальной задержкой для последующего алго-трейдинга.
**Принцип работы:** Headless-архитектура. Прямое подключение к WebSocket, нормализация "на лету", пакетная запись в Time-Series базу данных.

## 2. АРХИТЕКТУРА И СТЕК ТЕХНОЛОГИЙ

### 2.1. Технологический стек
*   **Runtime:** Python 3.11+ (c использованием `uvloop` для оптимизации Event Loop).
*   **База данных:** QuestDB (версия 7.4+ с поддержкой `ARRAY` типов).
*   **Протокол записи:** Influx Line Protocol (ILP) over TCP.
*   **Сериализация:** `orjson` (High-performance JSON).
*   **Контейнеризация:** Docker + Docker Compose.

### 2.2. Пайплайн данных
1.  **WebSocket Source:** Получение сырых JSON-сообщений (Deltas или Snapshots).
2.  **Normalization:** Приведение данных к единой структуре `UnifiedBook` в памяти.
3.  **Local State Management:** Для бирж с дельтами (Polymarket) — поддержание актуального слепка стакана.
4.  **Buffering:** Формирование пакетов данных (Batching).
5.  **Persistence:** Запись в QuestDB через ILP Sender с использованием нативных массивов.

## 3. МОДЕЛЬ ДАННЫХ (QUESTDB SCHEMA)

Используется схема с двумерными массивами (`DOUBLE[][]`), рекомендованная в документации QuestDB для хранения стаканов.
*   **Row 1:** Цены (Prices).
*   **Row 2:** Объемы (Volumes/Sizes).

### 3.1. Таблица `market_books` (L2 Snapshots)
```sql
CREATE TABLE market_books (
  ts TIMESTAMP,              -- Время получения пакета (Ingest Time)
  exchange SYMBOL,           -- 'HYPERLIQUID', 'POLYMARKET'
  pair SYMBOL,               -- 'BTC-USD', 'TRUMP-WIN'
  seq_id LONG,               -- Sequence ID (для контроля целостности потока)
  
  -- 2D Arrays: [ [price1, price2...], [size1, size2...] ]
  bids DOUBLE[][],           
  asks DOUBLE[][]
  
) timestamp(ts) PARTITION BY DAY WAL;
```

### 3.2. Таблица `market_trades` (Ticks)
```sql
CREATE TABLE market_trades (
  ts TIMESTAMP,
  exchange SYMBOL,
  pair SYMBOL,
  side SYMBOL,               -- 'B' или 'S'
  price DOUBLE,
  amount DOUBLE,
  cost DOUBLE                -- Вычисляемое поле (price * amount)
) timestamp(ts) PARTITION BY DAY WAL;
```

## 4. СПЕЦИФИКАЦИЯ МОДУЛЕЙ (PYTHON)

### 4.1. Внутренняя структура (Dataclasses)
```python
@dataclass
class OrderBookUpdate:
    exchange: str
    pair: str
    ts_ns: int
    seq_id: int
    # 2D структуры: [[prices...], [sizes...]]
    bids: list[list[float]] 
    asks: list[list[float]]
```

### 4.2. Коннекторы (Exchange Connectors)

#### **A. Hyperliquid Connector**
*   **Endpoint:** `wss://api.hyperliquid.xyz/ws`
*   **Channel:** `l2Book`
*   **Механика:** 
    *   Принимает полные снапшоты.
    *   Выполняет "unzip" уровней: разделяет пары `[price, size]` на два списка для формирования 2D массива.
    *   Отправляет данные в буфер записи.

#### **B. Polymarket Connector**
*   **Endpoint:** `wss://ws-clob.polymarket.com/ws/market`
*   **Механика:**
    *   **Startup:** Резолвинг `Slug` -> `TokenID` через Gamma API.
    *   **Stream:** Обработка сообщений типа `book` (Deltas).
    *   **State Machine:** Поддержание объекта `LocalOrderBook` (Hash Map `price -> size`). Применение дельт (удаление уровня при size=0, обновление при size>0).
    *   **Sampling:** Периодическая генерация снапшота (интервал настраивается, по умолчанию 100мс) из локального состояния для отправки в БД. Прямая запись дельт запрещена во избежание избыточной нагрузки на БД.

### 4.3. Модуль записи (QuestDB Writer)
*   Использование библиотеки `questdb-rs` (или реализация ILP клиента).
*   Формирование корректной строковой репрезентации массивов для ILP, если нативная поддержка в клиенте отсутствует.
*   Обработка ошибок подключения и ретраи (Backoff strategy).

## 5. КОНФИГУРАЦИЯ (config.toml)

```toml
[core]
log_level = "INFO"
flush_interval_ms = 50

[questdb]
host = "127.0.0.1"
port = 9000

[[exchange]]
name = "hyperliquid"
enabled = true
pairs = ["BTC", "ETH", "SOL", "HYPE"] 

[[exchange]]
name = "polymarket"
enabled = true
depth_limit = 50  # Обрезать стакан до топ-50 уровней перед записью
markets = [
  "will-trump-win-2024",
  "fed-rate-hike-march-2025"
]
```

## 6. ПЛАН РЕАЛИЗАЦИИ

### Фаза 1: Прототип (MVP)
1.  Развертывание инфраструктуры (QuestDB Docker).
2.  Реализация `QuestWriter` с поддержкой 2D массивов (`DOUBLE[][]`).
3.  Unit-тесты на формат записи массивов.

### Фаза 2: Коннекторы
1.  Реализация `HyperliquidConnector` (Snapshot logic).
2.  Реализация `PolymarketConnector` (Delta logic + LocalBook).
3.  Интеграционные тесты на стабильность соединения (24 часа).

### Фаза 3: Продакшн
1.  Контейнеризация приложения (`Dockerfile`).
2.  Настройка `Healthchecks` (мониторинг лага данных).
3.  Документация по развертыванию.

## 7. ТРЕБОВАНИЯ К ПРОИЗВОДИТЕЛЬНОСТИ
*   **Latency:** Время от получения WS сообщения до отправки в TCP сокет QuestDB < 5ms.
*   **Throughput:** Способность обрабатывать > 5000 апдейтов в секунду на одном ядре.
*   **Memory:** Строгий контроль утечек памяти при работе с `LocalOrderBook`.

