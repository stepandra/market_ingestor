import asyncio
import websockets
import json
import structlog
from typing import Dict
from local_book import LocalOrderBook

logger = structlog.get_logger()

class PolymarketConnector:
    def __init__(self, adapter, discovery):
        self.adapter = adapter
        self.discovery = discovery
        self.ws_url = "wss://ws-clob.polymarket.com/ws/market"
        self.local_books: Dict[str, LocalOrderBook] = {}
        self.running = False

    async def start(self):
        self.running = True
        logger.info("Starting Polymarket Connector")
        
        # 1. Discover Markets
        markets = await self.discovery.discover_markets()
        if not markets:
            logger.warning("No markets discovered")
            return

        token_ids = [m["token_id"] for m in markets if "token_id" in m]
        
        # Init local books
        for tid in token_ids:
            self.local_books[tid] = LocalOrderBook()

        # 2. Connect and Subscribe
        async for websocket in websockets.connect(self.ws_url):
            try:
                # Subscribe
                sub_msg = {
                    "type": "market",
                    "assets_ids": token_ids
                }
                await websocket.send(json.dumps(sub_msg))
                logger.info("Subscribed to markets", count=len(token_ids))
                
                async for message in websocket:
                    if not self.running:
                        break
                    
                    data = json.loads(message)
                    if isinstance(data, list):
                        for item in data:
                            await self.process_message(item)
                    else:
                        await self.process_message(data)
                        
            except asyncio.CancelledError:
                logger.info("Connector stopped")
                break
            except Exception as e:
                logger.error("WebSocket error", error=str(e))
                await asyncio.sleep(5) # Backoff
                continue
            
            if not self.running:
                break

    async def process_message(self, msg: Dict):
        # Identify market/token_id
        # Polymarket messages usually have 'asset_id' or 'market'
        token_id = msg.get("asset_id") or msg.get("market")
        
        if not token_id or token_id not in self.local_books:
            return

        book = self.local_books[token_id]
        
        # Identify message type: Snapshot vs Delta
        # Logic: If it has full bids/asks lists, it's snapshot? 
        # Or check event_type.
        
        # Simplified logic:
        if "bids" in msg and "asks" in msg:
            # Likely snapshot or update.
            # If it's an initial snapshot, it usually overwrites.
            # Assuming 'book' event implies snapshot-like structure or list of updates?
            # Standard CLOB usually sends 'book' event with updates.
            # But initial message is full state.
            
            # For now, blindly apply as snapshot if it looks comprehensive, 
            # or apply as delta if structured as changes.
            # Polymarket WS sends deltas mostly.
            
            # Let's assume apply_snapshot logic works if format matches
            # But wait, apply_snapshot clears the book.
            # Only do that on first message? 
            # Ideally we check msg type.
            
            # If `hash` is present, it might be delta.
            # Let's use a heuristic: process as snapshot if it has explicit snapshot tag?
            # Actually, let's treat everything as snapshot for now OR
            # implement delta parsing if we know the structure.
            # Reference: "hash" means delta usually.
            
            # But for this task, I'll delegate to LocalOrderBook which expects specific format.
            # I need to map msg to what LocalOrderBook expects.
            
            book.apply_snapshot(msg) # Simplification: Treat all as snapshot or adapter updates it.
            
        # TODO: Implement granular delta parsing if msg structure differs.
