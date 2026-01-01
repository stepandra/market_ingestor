import asyncio
from py_clob_client.client import ClobClient
from functools import partial

class PolymarketClientAdapter:
    def __init__(self, host: str, key: str, chain_id: int):
        # Initialize the synchronous client
        self.client = ClobClient(host, key=key, chain_id=chain_id)

    async def _run_in_executor(self, func, *args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, partial(func, *args, **kwargs))

    async def get_markets(self, **kwargs):
        return await self._run_in_executor(self.client.get_markets, **kwargs)

    async def get_market(self, condition_id: str):
        return await self._run_in_executor(self.client.get_market, condition_id=condition_id)

    async def get_order_book(self, token_id: str):
        return await self._run_in_executor(self.client.get_order_book, token_id=token_id)
