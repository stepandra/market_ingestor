import asyncio
import random
import time
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

import structlog

from questdb_writer import QuestDBWriter
from record_generators import prepare_book_record, prepare_trade_record

logger = structlog.get_logger()


def _seed_price_for_pair(pair: str) -> float:
    base = pair.split("-")[0].upper()
    if base == "BTC":
        return 60000.0
    if base == "ETH":
        return 3000.0
    if base == "SOL":
        return 100.0
    return 10.0


@dataclass
class SyntheticBook:
    bids: List[List[float]]
    asks: List[List[float]]


class SyntheticBookGenerator:
    def __init__(self, depth_levels: int, seed: int | None = None):
        self.depth_levels = depth_levels
        self.random = random.Random(seed)
        self.mid_prices: Dict[str, float] = {}

    def _next_mid(self, pair: str) -> float:
        mid = self.mid_prices.get(pair)
        if mid is None:
            mid = _seed_price_for_pair(pair)
        drift = self.random.uniform(-0.5, 0.5)
        mid = max(0.01, mid + drift)
        self.mid_prices[pair] = mid
        return mid

    def next_book(self, pair: str) -> SyntheticBook:
        mid = self._next_mid(pair)
        spread = max(0.01, self.random.uniform(0.01, 0.2))
        tick = max(0.01, self.random.uniform(0.01, 0.5))

        best_bid = mid - spread / 2
        best_ask = mid + spread / 2

        bid_prices = [round(best_bid - i * tick, 6) for i in range(self.depth_levels)]
        ask_prices = [round(best_ask + i * tick, 6) for i in range(self.depth_levels)]
        bid_sizes = [
            round(self.random.uniform(0.1, 5.0), 6) for _ in range(self.depth_levels)
        ]
        ask_sizes = [
            round(self.random.uniform(0.1, 5.0), 6) for _ in range(self.depth_levels)
        ]

        bids = [bid_prices, bid_sizes]
        asks = [ask_prices, ask_sizes]
        return SyntheticBook(bids=bids, asks=asks)


class SyntheticTradeGenerator:
    def __init__(self, book_generator: SyntheticBookGenerator, seed: int | None = None):
        self.book_generator = book_generator
        self.random = random.Random(seed)

    def next_trade(self, pair: str) -> Tuple[str, float, float]:
        mid = self.book_generator.mid_prices.get(pair, _seed_price_for_pair(pair))
        side = "B" if self.random.random() >= 0.5 else "S"
        price = round(mid + self.random.uniform(-0.05, 0.05), 6)
        amount = round(self.random.uniform(0.01, 2.0), 6)
        return side, price, amount


class IngestWorker:
    def __init__(
        self,
        writer: QuestDBWriter,
        exchange: str,
        pairs: Iterable[str],
        depth_levels: int = 10,
        interval_ms: int = 200,
        include_trades: bool = True,
        trade_ratio: float = 0.25,
        seed: int | None = None,
    ):
        self.writer = writer
        self.exchange = exchange
        self.pairs = list(pairs)
        self.interval_ms = interval_ms
        self.include_trades = include_trades
        self.trade_ratio = trade_ratio
        self._stop_event = asyncio.Event()
        self._seq_ids: Dict[str, int] = {}
        self._book_generator = SyntheticBookGenerator(depth_levels, seed=seed)
        self._trade_generator = SyntheticTradeGenerator(self._book_generator, seed=seed)
        self._random = random.Random(seed)

    def stop(self):
        self._stop_event.set()

    async def run_once(self):
        for pair in self.pairs:
            seq_id = self._seq_ids.get(pair, 0) + 1
            self._seq_ids[pair] = seq_id

            book = self._book_generator.next_book(pair)
            table, tags, fields, ts = prepare_book_record(
                self.exchange,
                pair,
                seq_id,
                book.bids,
                book.asks,
            )
            await self.writer.send_line(table, tags, fields, ts)

            if self.include_trades and self._random.random() < self.trade_ratio:
                side, price, amount = self._trade_generator.next_trade(pair)
                trade_table, trade_tags, trade_fields, trade_ts = prepare_trade_record(
                    self.exchange,
                    pair,
                    side,
                    price,
                    amount,
                )
                await self.writer.send_line(
                    trade_table, trade_tags, trade_fields, trade_ts
                )

    async def run(self):
        logger.info(
            "Ingest worker starting",
            exchange=self.exchange,
            pairs=self.pairs,
            interval_ms=self.interval_ms,
        )
        while not self._stop_event.is_set():
            start = time.monotonic()
            try:
                await self.run_once()
            except Exception as exc:
                logger.error("Ingest worker error", error=str(exc))
                await asyncio.sleep(1)
            elapsed_ms = (time.monotonic() - start) * 1000
            delay_ms = max(0, self.interval_ms - elapsed_ms)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=delay_ms / 1000)
            except asyncio.TimeoutError:
                pass

        logger.info("Ingest worker stopped")
