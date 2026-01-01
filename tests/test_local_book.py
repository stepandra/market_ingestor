import pytest
from decimal import Decimal
# from local_book import LocalOrderBook

def test_local_book_snapshot():
    from local_book import LocalOrderBook
    book = LocalOrderBook()
    
    snapshot = {
        "bids": [{"price": "0.60", "size": "100.0"}, {"price": "0.59", "size": "50.0"}],
        "asks": [{"price": "0.61", "size": "200.0"}, {"price": "0.62", "size": "150.0"}]
    }
    
    book.apply_snapshot(snapshot)
    
    assert book.get_bids()[0] == (0.60, 100.0)
    assert book.get_asks()[0] == (0.61, 200.0)

def test_local_book_delta_update():
    from local_book import LocalOrderBook
    book = LocalOrderBook()
    
    # Initial state
    snapshot = {
        "bids": [{"price": "0.50", "size": "100.0"}],
        "asks": [{"price": "0.51", "size": "100.0"}]
    }
    book.apply_snapshot(snapshot)
    
    # Update existing bid (change size)
    delta1 = {"side": "buy", "price": "0.50", "size": "150.0"}
    book.apply_delta(delta1)
    assert book.get_bids()[0] == (0.50, 150.0)
    
    # New bid (better price)
    delta2 = {"side": "buy", "price": "0.505", "size": "50.0"}
    book.apply_delta(delta2)
    assert book.get_bids()[0] == (0.505, 50.0)
    assert book.get_bids()[1] == (0.50, 150.0)
    
    # Remove bid (size 0)
    delta3 = {"side": "buy", "price": "0.505", "size": "0.0"}
    book.apply_delta(delta3)
    assert book.get_bids()[0] == (0.50, 150.0)

def test_local_book_delta_remove_nonexistent():
    from local_book import LocalOrderBook
    book = LocalOrderBook()
    # Removing a price that doesn't exist should be safe
    book.apply_delta({"side": "sell", "price": "0.99", "size": "0"})
    assert len(book.get_asks()) == 0
