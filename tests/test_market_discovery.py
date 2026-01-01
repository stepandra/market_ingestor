from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# from market_discovery import MarketDiscovery


@pytest.mark.asyncio
async def test_get_active_markets():
    from market_discovery import MarketDiscovery

    mock_adapter = MagicMock()
    mock_adapter.get_markets = AsyncMock(
        return_value=[
            {"token_id": "1", "slug": "market-1", "active": True},
            {"token_id": "2", "slug": "market-2", "active": False},
        ]
    )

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

    discovery = MarketDiscovery()

    # Mock Gamma response
    slug = "eth-updown-15m-1234567890"
    gamma_response = [
        {
            "id": "cond1",
            "slug": slug,
            "endDate": "2026-01-01T00:00:00Z",
            "markets": [{"conditionId": "cond1", "clobTokenId": "123"}],
        }
    ]

    with patch("market_discovery.requests.get") as mock_get:
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = gamma_response

        markets = await discovery.discover_markets(slugs=[slug])

        assert len(markets) > 0
        assert markets[0]["token_id"] == "123"
