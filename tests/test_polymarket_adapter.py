import pytest
import asyncio
from unittest.mock import MagicMock, patch
# from polymarket_adapter import PolymarketClientAdapter

@pytest.mark.asyncio
async def test_adapter_initialization():
    from polymarket_adapter import PolymarketClientAdapter
    
    with patch("polymarket_adapter.ClobClient") as MockClient:
        adapter = PolymarketClientAdapter(host="https://clob.polymarket.com", key="pk", chain_id=137)
        assert adapter.client is not None
        MockClient.assert_called_once()

@pytest.mark.asyncio
async def test_adapter_get_markets_async():
    from polymarket_adapter import PolymarketClientAdapter
    
    mock_markets = [{"token_id": "1", "slug": "market-1"}]
    
    with patch("polymarket_adapter.ClobClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.get_markets.return_value = mock_markets
        
        adapter = PolymarketClientAdapter(host="https://clob.polymarket.com", key="pk", chain_id=137)
        
        # Test that the method is awaitable
        result = await adapter.get_markets()
        
        assert result == mock_markets
        mock_instance.get_markets.assert_called_once()

@pytest.mark.asyncio
async def test_adapter_get_order_book_async():
    from polymarket_adapter import PolymarketClientAdapter
    
    mock_book = {"bids": [], "asks": []}
    
    with patch("polymarket_adapter.ClobClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.get_order_book.return_value = mock_book
        
        adapter = PolymarketClientAdapter(host="https://clob.polymarket.com", key="pk", chain_id=137)
        
        result = await adapter.get_order_book(token_id="123")
        
        assert result == mock_book
        mock_instance.get_order_book.assert_called_once_with(token_id="123")
