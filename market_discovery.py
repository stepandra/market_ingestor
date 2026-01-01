import requests
import asyncio
from typing import List, Dict
from datetime import datetime, timedelta, timezone

class MarketDiscovery:
    def __init__(self, adapter):
        self.adapter = adapter
        self.gamma_url = "https://gamma-api.polymarket.com"

    def _get_15m_timestamps(self) -> List[str]:
        # Generate next few 15m intervals
        # Logic: round up to next 15m, then generate X intervals
        now = datetime.now(timezone.utc)
        
        # Round to next 15m
        delta = timedelta(minutes=15)
        # We need a reference point.
        # Simple rounding:
        minute = now.minute
        next_minute = (minute // 15 + 1) * 15
        
        if next_minute == 60:
            next_interval = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        else:
            next_interval = now.replace(minute=next_minute, second=0, microsecond=0)
            
        timestamps = []
        # Generate next 4 intervals (1 hour window)
        for i in range(4):
            ts = next_interval + (delta * i)
            # Format: YYYY-MM-DD-HHMM (e.g. 2026-01-01-1200)
            # Wait, reference slug format is typically ISO-like or specific.
            # Example slug: "btc-updown-15m-2024-01-01-1200"
            timestamps.append(ts.strftime("%Y-%m-%d-%H%M"))
            
        return timestamps

    async def discover_markets(self, assets: List[str] = None) -> List[Dict]:
        """
        Discovers 15m up/down markets for given assets.
        """
        if not assets:
            assets = ["BTC", "ETH"]
            
        timestamps = self._get_15m_timestamps()
        slugs = []
        for asset in assets:
            for ts in timestamps:
                # Slug pattern: {asset}-updown-15m-{timestamp}
                # Asset usually lowercase
                slugs.append(f"{asset.lower()}-updown-15m-{ts}")
        
        # Fetch events for these slugs
        # Gamma allows filtering by slug? Or we construct query.
        # GET /events?slug=...
        
        loop = asyncio.get_running_loop()
        markets = []
        
        for slug in slugs:
            url = f"{self.gamma_url}/events"
            params = {"slug": slug}
            
            try:
                response = await loop.run_in_executor(None, lambda: requests.get(url, params=params))
                if response.status_code == 200:
                    events = response.json()
                    # Filter/Process
                    for event in events:
                        # Ensure it matches what we want (sometimes search is fuzzy)
                        if event.get("slug") != slug:
                            continue
                            
                        for market in event.get("markets", []):
                            condition_id = market.get("conditionId")
                            if condition_id:
                                try:
                                    market_data = await self.adapter.get_market(condition_id)
                                    if market_data:
                                        markets.append(market_data)
                                except Exception:
                                    pass
            except Exception:
                pass
                
        return markets
