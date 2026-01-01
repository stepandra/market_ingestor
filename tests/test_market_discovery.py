import pytest
from unittest.mock import MagicMock, patch, AsyncMock
# from market_discovery import MarketDiscovery

@pytest.mark.asyncio
async def test_get_active_markets():
    from market_discovery import MarketDiscovery
    
    mock_adapter = MagicMock()
    mock_adapter.get_markets = AsyncMock(return_value=[
        {"token_id": "1", "slug": "market-1", "active": True},
        {"token_id": "2", "slug": "market-2", "active": False}
    ])
    
    discovery = MarketDiscovery(mock_adapter)
    
    # Mocking Gamma API response if used, or just testing the logic that filters markets from CLOB
    # For this test, let's assume we implement a method that fetches and filters
    
    # If using Gamma, we'd mock requests.get or similar
    # For now, let's test a simple filter based on criteria
    
    markets = await discovery.get_active_markets()
    
    # Assuming the implementation filters by 'active' status or similar from CLOB if simple
    # Or if it mimics the reference, it constructs slugs.
    # The reference fetches from Gamma first.
    
    # Let's adjust the test to match the reference logic more closely: 
    # Fetch from Gamma -> Get Details from CLOB
    
    # I'll update the test to mock `requests.get` for Gamma
    pass

@pytest.mark.asyncio
async def test_discover_markets_logic():
    from market_discovery import MarketDiscovery
    
    mock_adapter = MagicMock()
    # Mock CLOB returning details for a condition ID
    mock_adapter.get_market = AsyncMock(return_value={"token_id": "123", "slug": "test-market"})
    
    discovery = MarketDiscovery(mock_adapter)
    
    # Mock Gamma response
    gamma_response = [
        {"id": "cond1", "slug": "test-market", "endDate": "2026-01-01T00:00:00Z"}
    ]
    
    with patch("market_discovery.requests.get") as mock_get:
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = gamma_response
        
        markets = await discovery.discover_markets(asset="ETH")
        
        assert len(markets) > 0
        assert markets[0]["token_id"] == "123"
