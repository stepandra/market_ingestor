import requests
import asyncio
from typing import List, Dict

class MarketDiscovery:
    def __init__(self, adapter):
        self.adapter = adapter
        self.gamma_url = "https://gamma-api.polymarket.com"

    async def get_active_markets(self):
        # Placeholder for simple logic if needed
        pass

    async def discover_markets(self, asset: str = None) -> List[Dict]:
        """
        Discovers markets using Gamma API and CLOB adapter.
        Ref logic: fetch from Gamma, then enrich with CLOB details.
        """
        # Example query to Gamma (simplified)
        # In reality, we might query events or specific markets
        params = {}
        if asset:
            params['slug'] = asset # This is a simplification
            
        # We might need a loop or specific endpoint. 
        # Using 'events' endpoint as a generic starting point or 'markets'
        url = f"{self.gamma_url}/events" 
        
        # Using run_in_executor for blocking requests
        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(None, lambda: requests.get(url, params=params))
        
        if response.status_code != 200:
            return []
            
        events = response.json()
        markets = []
        
        for event in events:
            # Events contain markets
            event_markets = event.get("markets", [])
            for market in event_markets:
                condition_id = market.get("conditionId")
                if not condition_id:
                    continue
                    
                # The test expects we call adapter.get_market or similar.
                # Let's assume we use get_market(condition_id=...)
                
                try:
                    # Fetch CLOB details
                    # Note: Fetching every single market might be slow/rate-limited.
                    # For discovery, we might just filter from Gamma and only fetch details for top ones.
                    # But for now, we try to fetch details to confirm it exists in CLOB.
                    market_data = await self.adapter.get_market(condition_id)
                    if market_data:
                        markets.append(market_data)
                except Exception:
                    # Ignore markets not found in CLOB or errors
                    pass
                
        return markets