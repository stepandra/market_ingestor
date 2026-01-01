import asyncio

import numpy as np
import pytest


class FakeSender:
    def __init__(self, protocol, host, port, protocol_version=None, **kwargs):
        self.protocol = protocol
        self.host = host
        self.port = port
        self.protocol_version = protocol_version
        self.established = False
        self.rows = []
        self.flush_count = 0
        self.closed = False

    def establish(self):
        self.established = True

    def row(self, table_name, *, symbols=None, columns=None, at=None):
        self.rows.append((table_name, symbols, columns, at))
        return self

    def flush(self):
        self.flush_count += 1

    def close(self):
        self.closed = True


@pytest.mark.asyncio
async def test_writer_connects_and_sends(monkeypatch):
    from questdb_writer import QuestDBWriter
    import questdb_writer as writer_module

    monkeypatch.setattr(writer_module, "Sender", FakeSender)

    writer = QuestDBWriter(host="127.0.0.1", port=9009)
    await writer.connect()

    await writer.send_line(
        "test_table",
        {"symbol": "BTC"},
        {"price": 100.0},
        timestamp=1234567890000,
    )
    await writer.close()

    assert writer._sender.established is True
    assert writer._sender.flush_count == 2
    assert writer._sender.rows[0][0] == "test_table"
    assert writer._sender.rows[0][1]["symbol"] == "BTC"
    assert writer._sender.rows[0][2]["price"] == 100.0

    assert writer._sender.rows[0][2]["price"] == 100.0

@pytest.mark.asyncio
async def test_writer_auto_connect(monkeypatch):
    import questdb_writer as writer_module
    from questdb_writer import QuestDBWriter

    monkeypatch.setattr(writer_module, "Sender", FakeSender)

    writer = QuestDBWriter(host="127.0.0.1", port=9009)
    await writer.send_line("auto_connect", {}, {"val": 1})
    await writer.close()

    assert writer._sender.established is True
    assert writer._sender.rows[0][0] == "auto_connect"
    assert writer._sender.rows[0][2]["val"] == 1


@pytest.mark.asyncio
async def test_writer_converts_arrays(monkeypatch):
    import questdb_writer as writer_module
    from questdb_writer import QuestDBWriter

    monkeypatch.setattr(writer_module, "Sender", FakeSender)

    writer = QuestDBWriter(host="127.0.0.1", port=9009)
    await writer.send_line(
        "array_table",
        {},
        {"bids": [[1.0, 2.0], [3.0, 4.0]]},
    )
    await writer.close()

    columns = writer._sender.rows[0][2]
    assert isinstance(columns["bids"], np.ndarray)
    assert columns["bids"].shape == (2, 2)
