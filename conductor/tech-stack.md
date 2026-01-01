# Technology Stack: market-ingestor

## Core Runtime
- **Language:** Python 3.11+
- **Event Loop:** `uvloop` (Mandatory for high-performance async I/O)

## Data Storage & Protocols
- **Primary Database:** QuestDB (Version 7.4+ with support for `DOUBLE[][]` arrays)
- **Ingestion Protocol:** Influx Line Protocol (ILP) over TCP
- **External Data Source:** WebSocket (Real-time L2 orderbook feeds)

## Key Libraries
- **Serialization:** `orjson` (Fast JSON parsing/generation)
- **Database Client:** `questdb-rs` or native ILP implementation for high-throughput writes
- **Concurrency:** `asyncio` for managing multiple exchange connections

## Infrastructure & Deployment
- **Containerization:** Docker
- **Orchestration:** Docker Compose
- **Environment Management:** Python `venv` or `poetry` (to be determined)
