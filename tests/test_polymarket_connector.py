import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
import json
# from polymarket_connector import PolymarketConnector

@pytest.mark.asyncio
async def test_connector_start_and_subscribe():
    from polymarket_connector import PolymarketConnector
    
    mock_adapter = MagicMock()
    mock_discovery = MagicMock()
    mock_discovery.discover_markets = AsyncMock(return_value=[
        {"token_id": "1", "slug": "market-1"}
    ])
    
    connector = PolymarketConnector(mock_adapter, mock_discovery)
    
    # Mock websockets.connect to be an async iterator
    with patch("polymarket_connector.websockets.connect") as mock_ws_connect:
        mock_ws = AsyncMock()
        
        # Setup async iterator protocol
        # The iterator yields the websocket object
        async def async_iter():
            yield mock_ws
            
        mock_ws_connect.return_value = async_iter()
        
        # Mock receiving a message then stopping (to break the inner loop)
        # The inner loop iterates over `websocket`.
        # So `mock_ws` must also be an async iterator yielding messages.
        
        async def msg_iter():
            yield json.dumps([{"event_type": "book", "market": "1", "data": []}])
            # Wait a bit to ensure processing happens
            await asyncio.sleep(0.01)
            # Raise CancelledError to simulate stop or just break
            # In the code: `async for message in websocket:`
            # If we run out of items, the loop finishes.
            # But we need to ensure the outer loop also finishes or we handle it.
            
        mock_ws.__aiter__.side_effect = msg_iter
        
        # Start the connector
        # We need to stop it manually since the outer loop `async for websocket in connect` might go forever if mocked that way.
        # But here `async_iter` yields only once.
        
        task = asyncio.create_task(connector.start())
        await asyncio.sleep(0.1)
        connector.running = False # Stop loop
        await task
            
        mock_discovery.discover_markets.assert_called_once()
        # Check subscription message sent
        mock_ws.send.assert_called()
        call_args = mock_ws.send.call_args[0][0]
        # Polymarket subscription usually has type="market"
        assert "market" in call_args
        assert "1" in call_args

@pytest.mark.asyncio
async def test_connector_message_processing():
    from polymarket_connector import PolymarketConnector
    
    mock_adapter = MagicMock()
    mock_discovery = MagicMock()
    
    connector = PolymarketConnector(mock_adapter, mock_discovery)
    
    # Init a local book for market "1"
    connector.local_books["1"] = MagicMock()
    
    # Test Snapshot
    snapshot_msg = {
        "event_type": "book",
        "market": "1",
        "timestamp": "123456",
        "bids": [{"price": "0.5", "size": "100"}],
        "asks": [{"price": "0.6", "size": "100"}]
    }
    
    await connector.process_message(snapshot_msg)
    connector.local_books["1"].apply_snapshot.assert_called_once()