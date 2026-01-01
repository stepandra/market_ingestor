from ilp_utils import format_ilp_2d_array
import time

def prepare_book_record(exchange: str, pair: str, seq_id: int, bids: list, asks: list, timestamp: int = None):
    if timestamp is None:
        timestamp = int(time.time() * 1e9)
        
    tags = {
        "exchange": exchange,
        "pair": pair
    }
    
    fields = {
        "seq_id": seq_id,
        "bids": format_ilp_2d_array(bids),
        "asks": format_ilp_2d_array(asks)
    }
    
    return "market_books", tags, fields, timestamp

def prepare_trade_record(exchange: str, pair: str, side: str, price: float, amount: float, timestamp: int = None):
    if timestamp is None:
        timestamp = int(time.time() * 1e9)
    
    tags = {
        "exchange": exchange,
        "pair": pair,
        "side": side
    }
    
    fields = {
        "price": price,
        "amount": amount,
        "cost": price * amount
    }
    
    return "market_trades", tags, fields, timestamp
