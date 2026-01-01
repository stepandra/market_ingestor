from polymarket_ingest_worker import (
    _filter_updown_slugs,
    _is_allowed_slug,
    _levels_to_rows,
    _looks_like_token_ids,
    _normalize_assets,
    _normalize_delta,
    _normalize_intervals,
    _normalize_levels,
)


def test_normalize_levels_accepts_dicts_and_lists():
    levels = [{"price": "0.5", "size": "10"}, ["0.6", "5"]]
    normalized = _normalize_levels(levels)

    assert normalized == [
        {"price": "0.5", "size": "10"},
        {"price": "0.6", "size": "5"},
    ]


def test_normalize_delta_maps_side_and_fields():
    delta = _normalize_delta({"side": "bid", "price": "0.51", "size": "7"})
    assert delta["side"] == "buy"
    assert delta["price"] == "0.51"
    assert delta["size"] == "7"


def test_levels_to_rows_applies_depth_limit():
    levels = [(3.0, 1.0), (2.0, 2.0), (1.0, 3.0)]
    rows = _levels_to_rows(levels, depth_limit=2)
    assert rows == [[3.0, 2.0], [1.0, 2.0]]


def test_filter_updown_slugs():
    slugs = ["btc-updown-15m-1", "eth-spot-1", "eth-updown-15m-2"]
    assert _filter_updown_slugs(slugs) == [
        "btc-updown-15m-1",
        "eth-updown-15m-2",
    ]


def test_looks_like_token_ids():
    assert _looks_like_token_ids(["123", "456"]) is True
    assert _looks_like_token_ids(["btc", "123"]) is False


def test_is_allowed_slug():
    assert _is_allowed_slug("btc-updown-15m-123", ["BTC"], ["15m"]) is True
    assert _is_allowed_slug("eth-updown-2h-123", ["ETH"], ["1h"]) is False


def test_normalize_assets_filters():
    assert _normalize_assets(["BTC", "DOGE"]) == ["btc"]


def test_normalize_intervals_filters():
    assert _normalize_intervals(["15m", "2h", "4h"]) == ["15m", "4h"]
