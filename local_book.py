from sortedcontainers import SortedDict
from typing import Dict, List, Tuple

class LocalOrderBook:
    def __init__(self):
        # Bids: key=price (float), value=size (float). 
        # SortedDict sorts by key ascending. Since bids are best high, we need to handle that.
        # Standard approach: store negative price for bids to sort descending naturally 
        # OR just iterate appropriately.
        # Let's use simple dicts for now if performance allows, but for "high-performance" 
        # we usually want SortedDict or just lists if small. Polymarket books aren't huge.
        # Let's use SortedDict for O(log n) updates.
        
        # Bids: Descending price (Best is Highest)
        # Asks: Ascending price (Best is Lowest)
        
        # NOTE: SortedDict keys are prices.
        self._bids = SortedDict() 
        self._asks = SortedDict()

    def apply_snapshot(self, snapshot: Dict):
        self._bids.clear()
        self._asks.clear()
        
        for item in snapshot.get("bids", []):
            price = float(item["price"])
            size = float(item["size"])
            if size > 0:
                self._bids[price] = size
                
        for item in snapshot.get("asks", []):
            price = float(item["price"])
            size = float(item["size"])
            if size > 0:
                self._asks[price] = size

    def apply_delta(self, delta: Dict):
        # Delta: {side: "buy"|"sell", price: "0.50", size: "100"}
        # If size is 0, remove.
        side = delta["side"]
        price = float(delta["price"])
        size = float(delta["size"])
        
        book = self._bids if side == "buy" else self._asks
        
        if size == 0:
            if price in book:
                del book[price]
        else:
            book[price] = size

    def get_bids(self) -> List[Tuple[float, float]]:
        # Return list of (price, size) sorted by price descending
        return [(price, self._bids[price]) for price in reversed(self._bids)]

    def get_asks(self) -> List[Tuple[float, float]]:
        # Return list of (price, size) sorted by price ascending
        return [(price, self._asks[price]) for price in self._asks]
