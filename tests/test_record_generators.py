import numpy as np
import pytest


def test_prepare_book_record():
    from record_generators import prepare_book_record

    exchange = "HYPERLIQUID"
    pair = "BTC-USD"
    seq_id = 1001
    bids = [[60000.0, 59990.0], [1.5, 2.0]]
    asks = [[60010.0, 60020.0], [1.0, 0.5]]
    timestamp = 1600000000000000000

    table, tags, fields, ts = prepare_book_record(
        exchange, pair, seq_id, bids, asks, timestamp
    )

    assert table == "market_books"
    assert tags["exchange"] == exchange
    assert tags["pair"] == pair
    assert fields["seq_id"] == seq_id

    assert isinstance(fields["bids"], np.ndarray)
    assert isinstance(fields["asks"], np.ndarray)
    assert np.array_equal(fields["bids"], np.asarray(bids, dtype=float))
    assert np.array_equal(fields["asks"], np.asarray(asks, dtype=float))
    assert ts == timestamp


def test_prepare_trade_record():
    from record_generators import prepare_trade_record

    exchange = "POLYMARKET"
    pair = "TRUMP-WIN"
    side = "B"
    price = 0.55
    amount = 1000.0
    timestamp = 1600000000000000000

    table, tags, fields, ts = prepare_trade_record(
        exchange, pair, side, price, amount, timestamp
    )

    assert table == "market_trades"
    assert tags["exchange"] == exchange
    assert tags["pair"] == pair
    assert tags["side"] == side
    assert fields["price"] == price
    assert fields["amount"] == amount
    assert fields["cost"] == price * amount
    assert ts == timestamp
