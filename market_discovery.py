import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, List

import requests
import structlog

logger = structlog.get_logger()


class MarketDiscovery:
    def __init__(self, adapter=None):
        self.adapter = adapter
        self.gamma_url = "https://gamma-api.polymarket.com"

    def _get_interval_timestamps(self, interval_seconds: int, steps: int) -> List[int]:
        now = datetime.now(timezone.utc)
        current_ts = int(now.timestamp())
        start_ts = (current_ts // interval_seconds) * interval_seconds
        return [start_ts + (interval_seconds * i) for i in range(steps)]

    def build_updown_slugs(
        self, assets: List[str], intervals: List[str], lookahead_steps: int
    ) -> List[str]:
        interval_map = {"15m": 15 * 60, "1h": 60 * 60, "4h": 4 * 60 * 60}
        assets = [asset.lower() for asset in assets]
        slugs: List[str] = []
        for interval in intervals:
            interval_seconds = interval_map.get(interval)
            if not interval_seconds:
                logger.info("Skipping unknown interval", interval=interval)
                continue
            for ts in self._get_interval_timestamps(interval_seconds, lookahead_steps):
                for asset in assets:
                    slugs.append(f"{asset}-updown-{interval}-{ts}")
        if slugs:
            logger.info(
                "Built updown slugs",
                assets=assets,
                intervals=intervals,
                lookahead_steps=lookahead_steps,
                total=len(slugs),
                sample=slugs[:5],
            )
        return slugs

    async def discover_markets(
        self,
        assets: List[str] = None,
        asset: str = None,
        slugs: List[str] = None,
    ) -> List[Dict]:
        """
        Discovers markets either by explicit slugs or by generating 15m up/down slugs.
        """
        if slugs:
            return await self._discover_by_slugs(slugs)

        if asset:
            assets = [asset]

        if not assets:
            assets = ["BTC", "ETH"]

        slugs = self.build_updown_slugs(assets, ["15m"], lookahead_steps=4)

        # Fetch events for these slugs
        # Gamma allows filtering by slug? Or we construct query.
        # GET /events?slug=...

        return await self._discover_by_slugs(slugs)

    def _extract_token_id(self, market: Dict) -> str | None:
        for key in (
            "clobTokenId",
            "clob_token_id",
            "token_id",
            "tokenId",
            "asset_id",
        ):
            value = market.get(key)
            if value is not None and value != "":
                return str(value)
        return None

    async def _discover_by_slugs(self, slugs: List[str]) -> List[Dict]:
        loop = asyncio.get_running_loop()
        markets: List[Dict] = []
        skipped = 0
        missing_token_id = 0
        request_failures = 0

        for slug in slugs:
            if "updown" not in slug:
                logger.info("Skipping non-updown slug", slug=slug)
                skipped += 1
                continue
            url = f"{self.gamma_url}/events"
            params = {"slug": slug}

            try:
                response = await loop.run_in_executor(
                    None, lambda: requests.get(url, params=params, timeout=5)
                )
                if response.status_code != 200:
                    if request_failures < 3:
                        logger.warning(
                            "Gamma request failed",
                            slug=slug,
                            status=response.status_code,
                        )
                    request_failures += 1
                    continue
                events = response.json()
                for event in events:
                    event_slug = event.get("slug") or ""
                    if event_slug != slug or "updown" not in event_slug:
                        if event_slug and "updown" not in event_slug:
                            logger.info("Skipping non-updown event", slug=event_slug)
                        continue

                    for market in event.get("markets", []):
                        condition_id = market.get("conditionId")
                        token_id = self._extract_token_id(market)
                        if token_id:
                            markets.append({"token_id": token_id, "slug": event_slug})
                            continue

                        if not condition_id or not self.adapter:
                            missing_token_id += 1
                            continue

                        try:
                            market_data = await self.adapter.get_market(condition_id)
                            if market_data:
                                markets.append(market_data)
                        except Exception:
                            missing_token_id += 1
                            continue
            except Exception:
                request_failures += 1
                if request_failures < 3:
                    logger.warning("Gamma request error", slug=slug)
                continue

        logger.info(
            "Gamma discovery complete",
            requested=len(slugs),
            skipped=skipped,
            found=len(markets),
            missing_token_id=missing_token_id,
            request_failures=request_failures,
        )
        return markets
