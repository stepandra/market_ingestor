import pytest
import asyncio
import os
from polymarket_adapter import PolymarketClientAdapter
from market_discovery import MarketDiscovery
from polymarket_connector import PolymarketConnector

# Skip if explicitly requested or in CI without network
@pytest.mark.skipif(os.environ.get("SKIP_LIVE_TESTS"), reason="Skipping live tests")
@pytest.mark.asyncio
async def test_live_connection_and_discovery():
    # Use Polygon Mainnet Chain ID 137
    # Dummy key might work for public read-only requests depending on client validation
    # If client checks format, we need a valid-looking key.
    # 0x... 64 hex chars
    dummy_key = "0x" + "0"*64 
    
    adapter = PolymarketClientAdapter(host="https://clob.polymarket.com", key=dummy_key, chain_id=137)
    discovery = MarketDiscovery(adapter)
    connector = PolymarketConnector(adapter, discovery)
    
    # Test Discovery (Gamma API)
    # This hits real API
    markets = await discovery.discover_markets()
    assert isinstance(markets, list)
    # It might be empty if no markets match criteria or filtered, but it shouldn't crash.
    
    if len(markets) > 0:
        # Test WS connection for short duration
        # We start it as a task and cancel it after a few seconds
        task = asyncio.create_task(connector.start())
        
        # Wait for some time to allow connection and subscription
        await asyncio.sleep(5)
        
        connector.running = False
        try:
            await task
        except Exception:
            pass
            
        # Check if we have any local books initialized
        assert len(connector.local_books) > 0
