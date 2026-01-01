import pytest

from ingest_worker import IngestWorker, SyntheticBookGenerator


class FakeWriter:
    def __init__(self):
        self.calls = []

    async def send_line(self, table, tags, fields, ts):
        self.calls.append((table, tags, fields, ts))


def test_synthetic_book_generator_shape():
    generator = SyntheticBookGenerator(depth_levels=3, seed=7)
    book = generator.next_book("BTC-USD")

    assert len(book.bids) == 2
    assert len(book.asks) == 2
    assert len(book.bids[0]) == 3
    assert len(book.bids[1]) == 3
    assert len(book.asks[0]) == 3
    assert len(book.asks[1]) == 3
    assert book.bids[0][0] >= book.bids[0][1]
    assert book.asks[0][0] <= book.asks[0][1]


@pytest.mark.asyncio
async def test_ingest_worker_run_once():
    writer = FakeWriter()
    worker = IngestWorker(
        writer=writer,
        exchange="TEST",
        pairs=["BTC-USD"],
        depth_levels=2,
        include_trades=True,
        trade_ratio=1.0,
        seed=5,
    )

    await worker.run_once()

    tables = [call[0] for call in writer.calls]
    assert "market_books" in tables
    assert "market_trades" in tables
