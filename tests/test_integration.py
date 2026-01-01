import asyncio
import time

import numpy as np
import pytest
import requests
from questdb.ingress import IngressError, Protocol, Sender, TimestampNanos

from questdb_writer import QuestDBWriter
from record_generators import prepare_book_record, prepare_trade_record

QUESTDB_HOST = "127.0.0.1"
QUESTDB_ILP_PORT = 9009


def _supports_ilp_arrays() -> bool:
    sender = Sender(Protocol.Tcp, QUESTDB_HOST, QUESTDB_ILP_PORT, protocol_version=2)
    try:
        sender.establish()
        sender.row(
            "ilp_array_probe",
            columns={"vals": np.array([[1.0, 2.0]])},
            at=TimestampNanos(int(time.time() * 1e9)),
        )
        sender.flush()
        return True
    except IngressError:
        return False
    finally:
        try:
            sender.close()
        except Exception:
            pass


# @pytest.mark.skipif(not is_questdb_up(), reason="QuestDB is not running")
@pytest.mark.asyncio
async def test_end_to_end_book_ingestion():
    if not _supports_ilp_arrays():
        pytest.skip("QuestDB ILP arrays require protocol v2 (QuestDB >= 9.0).")

    writer = QuestDBWriter(QUESTDB_HOST, QUESTDB_ILP_PORT)
    await writer.connect()

    exchange = "INTEGRATION_TEST"
    pair = "ETH-USD"
    seq_id = 555
    bids = [[3000.0], [10.0]]
    asks = [[3001.0], [10.0]]

    table, tags, fields, ts = prepare_book_record(exchange, pair, seq_id, bids, asks)
    await writer.send_line(table, tags, fields, ts)

    # Wait for QuestDB to commit (ILP has a lag)
    await asyncio.sleep(2)

    # Query via REST API
    query = f"SELECT * FROM {table} WHERE exchange = '{exchange}' AND seq_id = {seq_id}"
    response = requests.get(
        f"http://{QUESTDB_HOST}:{QUESTDB_REST_PORT}/exec", params={"query": query}
    )
    query = f"SELECT * FROM {table} WHERE exchange = '{exchange}' AND seq_id = {seq_id}"
    response = requests.get(
        f"http://{QUESTDB_HOST}:{QUESTDB_REST_PORT}/exec", params={"query": query}
    )
    data = response.json()

    if "error" in data:
        # If table doesn't exist yet (first insert might be slow or wal lag), it might be an error
        pytest.fail(f"QuestDB Query Error: {data['error']}")

    print(f"DEBUG RESPONSE: {data}")

    assert "dataset" in data, f"No dataset in response: {data}"
    assert len(data["dataset"]) > 0, "No rows returned"

    row = data["dataset"][0]
    col_names = [c["name"] for c in data["columns"]]
    row_dict = dict(zip(col_names, row))

    assert row_dict["exchange"] == exchange
    assert row_dict["pair"] == pair
    assert row_dict["seq_id"] == seq_id
    assert row_dict["bids"][0][0] == 3000.0

    await writer.close()
