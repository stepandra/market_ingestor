import asyncio
import contextlib
import json
import socket
import time
from typing import Dict, Iterable, List, Tuple
from urllib.parse import urlparse

import structlog
import websockets

from local_book import LocalOrderBook
from market_discovery import MarketDiscovery
from polymarket_adapter import PolymarketClientAdapter
from questdb_writer import QuestDBWriter
from record_generators import prepare_book_record

logger = structlog.get_logger()

_ALLOWED_ASSETS = {"btc", "eth", "sol", "xrp"}


def _filter_updown_slugs(slugs: Iterable[str]) -> List[str]:
    return [slug for slug in slugs if "updown" in slug]


def _normalize_assets(assets: Iterable[str]) -> List[str]:
    normalized = [asset.lower() for asset in assets]
    filtered = [asset for asset in normalized if asset in _ALLOWED_ASSETS]
    if not filtered:
        logger.info(
            "No valid assets provided; defaulting to top assets", assets=normalized
        )
        return sorted(_ALLOWED_ASSETS)
    if len(filtered) != len(normalized):
        skipped = [asset for asset in normalized if asset not in _ALLOWED_ASSETS]
        logger.info("Skipping unsupported assets", skipped=skipped)
    return filtered


def _normalize_intervals(intervals: Iterable[str]) -> List[str]:
    allowed = {"15m", "1h", "4h"}
    normalized = [interval.strip() for interval in intervals if interval.strip()]
    filtered = [interval for interval in normalized if interval in allowed]
    if not filtered:
        logger.info(
            "No valid intervals provided; defaulting to 15m/1h/4h",
            intervals=normalized,
        )
        return sorted(allowed)
    if len(filtered) != len(normalized):
        skipped = [interval for interval in normalized if interval not in allowed]
        logger.info("Skipping unsupported intervals", skipped=skipped)
    return filtered


def _is_allowed_slug(
    slug: str, assets: Iterable[str], intervals: Iterable[str]
) -> bool:
    parts = slug.split("-")
    if len(parts) < 4:
        return False
    asset, updown, interval, ts = parts[0], parts[1], parts[2], parts[3]
    if updown != "updown":
        return False
    if asset not in {a.lower() for a in assets}:
        return False
    if interval not in set(intervals):
        return False
    return ts.isdigit()


def _looks_like_token_ids(values: Iterable[str]) -> bool:
    values = list(values)
    if not values:
        return False
    return all(str(value).strip().isdigit() for value in values)


def _looks_like_hex_key(value: str) -> bool:
    if not value:
        return False
    key = value.strip()
    if key.lower().startswith("0x"):
        key = key[2:]
    if len(key) != 64:
        return False
    try:
        int(key, 16)
        return True
    except ValueError:
        return False


def _normalize_levels(levels: Iterable) -> List[Dict[str, str]]:
    normalized = []
    for item in levels or []:
        if isinstance(item, dict):
            price = item.get("price") or item.get("p")
            size = item.get("size") or item.get("s")
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            price, size = item[0], item[1]
        else:
            continue
        if price is None or size is None:
            continue
        normalized.append({"price": str(price), "size": str(size)})
    return normalized


def _normalize_delta(change: Dict) -> Dict[str, str]:
    side = change.get("side") or change.get("s")
    if side in ("bid", "b"):
        side = "buy"
    elif side in ("ask", "a"):
        side = "sell"
    price = change.get("price") or change.get("p")
    size = change.get("size") or change.get("s") or change.get("amount")
    return {"side": side, "price": str(price), "size": str(size)}


def _levels_to_rows(
    levels: List[Tuple[float, float]], depth_limit: int
) -> List[List[float]]:
    limited = levels[:depth_limit] if depth_limit > 0 else levels
    prices = [price for price, _ in limited]
    sizes = [size for _, size in limited]
    return [prices, sizes]


class PolymarketIngestWorker:
    def __init__(
        self,
        writer: QuestDBWriter,
        host: str,
        ws_url: str,
        api_key: str,
        chain_id: int,
        markets: List[str],
        token_ids: List[str],
        assets: List[str],
        intervals: List[str],
        lookahead_steps: int,
        refresh_interval_ms: int,
        depth_limit: int = 50,
        snapshot_interval_ms: int = 100,
    ):
        self.writer = writer
        self.host = host
        self.ws_url = ws_url
        self.api_key = api_key
        self.chain_id = chain_id
        self.depth_limit = depth_limit
        self.snapshot_interval_ms = snapshot_interval_ms
        self._stop_event = asyncio.Event()
        self._subscription_event = asyncio.Event()
        self._seq_ids: Dict[str, int] = {}
        self._local_books: Dict[str, LocalOrderBook] = {}
        self._pair_by_token: Dict[str, str] = {}
        self._websocket = None

        self._markets = markets
        self._token_ids = token_ids
        self._assets = _normalize_assets(assets)
        self._intervals = _normalize_intervals(intervals)
        self._lookahead_steps = lookahead_steps
        self._refresh_interval_ms = refresh_interval_ms

    def stop(self):
        self._stop_event.set()

    async def _resolve_markets(self) -> List[str]:
        if self._token_ids:
            for token_id in self._token_ids:
                self._pair_by_token[token_id] = token_id
            logger.info(
                "Polymarket token IDs supplied; skipping slug filtering",
                count=len(self._token_ids),
            )
            return self._token_ids

        if self._assets and _looks_like_token_ids(self._assets):
            self._token_ids = [str(token_id) for token_id in self._assets]
            for token_id in self._token_ids:
                self._pair_by_token[token_id] = token_id
            logger.info(
                "Treating POLYMARKET_ASSETS as token IDs",
                count=len(self._token_ids),
            )
            return self._token_ids

        adapter = None
        if _looks_like_hex_key(self.api_key):
            adapter = PolymarketClientAdapter(
                host=self.host, key=self.api_key, chain_id=self.chain_id
            )
        else:
            if self.api_key:
                logger.warning("Polymarket key invalid; skipping CLOB lookups")
            else:
                logger.warning("Polymarket key missing; skipping CLOB lookups")
        discovery = MarketDiscovery(adapter)
        filtered_slugs = [
            slug
            for slug in _filter_updown_slugs(self._markets)
            if _is_allowed_slug(slug, self._assets, self._intervals)
        ]
        if self._markets and len(filtered_slugs) != len(self._markets):
            skipped = [slug for slug in self._markets if slug not in filtered_slugs]
            logger.info("Filtered non-updown or non-target slugs", skipped=skipped)

        if filtered_slugs:
            logger.info(
                "Resolving Polymarket slugs",
                total=len(filtered_slugs),
                sample=filtered_slugs[:5],
            )
            markets = await discovery.discover_markets(slugs=filtered_slugs)
        else:
            slugs = discovery.build_updown_slugs(
                self._assets, self._intervals, self._lookahead_steps
            )
            logger.info(
                "Resolving generated Polymarket slugs",
                total=len(slugs),
                sample=slugs[:5],
            )
            markets = await discovery.discover_markets(slugs=slugs)

        token_ids: List[str] = []
        for market in markets:
            token_id = (
                market.get("token_id")
                or market.get("asset_id")
                or market.get("tokenId")
            )
            if not token_id:
                continue
            token_ids.append(str(token_id))
            pair = market.get("slug") or market.get("name") or str(token_id)
            self._pair_by_token[str(token_id)] = pair
        logger.info(
            "Resolved Polymarket tokens",
            count=len(token_ids),
            sample=token_ids[:5],
        )
        return token_ids

    async def _refresh_markets_loop(self):
        while not self._stop_event.is_set():
            logger.info(
                "Refreshing Polymarket markets",
                assets=self._assets,
                intervals=self._intervals,
                lookahead_steps=self._lookahead_steps,
            )
            try:
                token_ids = await self._resolve_markets()
            except Exception as exc:
                logger.error("Failed to resolve Polymarket markets", error=str(exc))
                token_ids = []
            if not token_ids and not self._local_books:
                logger.warning("No Polymarket tokens resolved on refresh")
            new_token_ids = [tid for tid in token_ids if tid not in self._local_books]
            for token_id in new_token_ids:
                self._local_books[token_id] = LocalOrderBook()
                self._pair_by_token.setdefault(token_id, token_id)
            if new_token_ids:
                logger.info(
                    "Discovered new Polymarket tokens",
                    count=len(new_token_ids),
                    sample=new_token_ids[:5],
                )
                self._subscription_event.set()
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._refresh_interval_ms / 1000,
                )
            except asyncio.TimeoutError:
                pass

    async def _subscription_loop(self, websocket):
        while not self._stop_event.is_set():
            await self._subscription_event.wait()
            self._subscription_event.clear()
            token_ids = list(self._local_books.keys())
            if not token_ids:
                continue
            sub_msg = {"type": "market", "assets_ids": token_ids}
            await websocket.send(json.dumps(sub_msg))
            logger.info("Updated Polymarket subscription", count=len(token_ids))

    async def _snapshot_loop(self):
        while not self._stop_event.is_set():
            timestamp_ns = time.time_ns()
            for token_id, book in self._local_books.items():
                bids = _levels_to_rows(book.get_bids(), self.depth_limit)
                asks = _levels_to_rows(book.get_asks(), self.depth_limit)
                if not bids[0] and not asks[0]:
                    continue
                seq_id = self._seq_ids.get(token_id, 0) + 1
                self._seq_ids[token_id] = seq_id
                pair = self._pair_by_token.get(token_id, token_id)
                table, tags, fields, ts = prepare_book_record(
                    "POLYMARKET",
                    pair,
                    seq_id,
                    bids,
                    asks,
                    timestamp_ns,
                )
                await self.writer.send_line(table, tags, fields, ts)
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self.snapshot_interval_ms / 1000,
                )
            except asyncio.TimeoutError:
                pass

    async def _handle_message(self, msg: Dict):
        token_id = msg.get("asset_id") or msg.get("market") or msg.get("token_id")
        if token_id is None:
            return
        token_id = str(token_id)
        book = self._local_books.get(token_id)
        if book is None:
            return

        payload = msg.get("data") if isinstance(msg.get("data"), dict) else msg

        if "bids" in payload or "asks" in payload:
            snapshot = {
                "bids": _normalize_levels(payload.get("bids")),
                "asks": _normalize_levels(payload.get("asks")),
            }
            book.apply_snapshot(snapshot)
            return

        changes = payload.get("changes") if isinstance(payload, dict) else None
        if changes is None:
            changes = msg.get("changes") or msg.get("data")
        if isinstance(changes, list):
            for change in changes:
                delta = _normalize_delta(change)
                if delta.get("side") in ("buy", "sell"):
                    book.apply_delta(delta)
            return

        if msg.get("side") and (msg.get("price") or msg.get("p")):
            delta = _normalize_delta(msg)
            if delta.get("side") in ("buy", "sell"):
                book.apply_delta(delta)

    async def _ws_loop(self, token_ids: List[str]):
        if not self.ws_url or not self.ws_url.strip():
            logger.error("Polymarket WS URL is empty", ws_url=self.ws_url)
            return
        logger.info("Connecting to Polymarket WS", ws_url=self.ws_url)
        parsed = urlparse(self.ws_url)
        host = parsed.hostname
        port = parsed.port or (443 if parsed.scheme == "wss" else 80)
        if host:
            try:
                infos = await asyncio.get_running_loop().getaddrinfo(
                    host, port, type=socket.SOCK_STREAM
                )
                addresses = sorted({info[4][0] for info in infos})
                logger.info(
                    "Resolved Polymarket WS host",
                    host=host,
                    port=port,
                    addresses=addresses,
                )
            except Exception as exc:
                logger.error(
                    "Failed to resolve Polymarket WS host",
                    host=host,
                    port=port,
                    error=str(exc),
                )
        async for websocket in websockets.connect(self.ws_url):
            try:
                self._websocket = websocket
                self._subscription_event.set()
                subscription_task = asyncio.create_task(
                    self._subscription_loop(websocket)
                )

                async for message in websocket:
                    if self._stop_event.is_set():
                        break
                    data = json.loads(message)
                    if isinstance(data, list):
                        for item in data:
                            await self._handle_message(item)
                    else:
                        await self._handle_message(data)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Polymarket WS error", error=str(exc))
                await asyncio.sleep(2)
            finally:
                if self._websocket is websocket:
                    self._websocket = None
                if "subscription_task" in locals():
                    subscription_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await subscription_task

            if self._stop_event.is_set():
                break

    async def run(self):
        refresh_task = asyncio.create_task(self._refresh_markets_loop())
        snapshot_task = asyncio.create_task(self._snapshot_loop())
        try:
            while not self._stop_event.is_set() and not self._local_books:
                logger.info("Waiting for Polymarket tokens before WS connect")
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=5)
                except asyncio.TimeoutError:
                    pass

            if not self._local_books:
                logger.warning("No Polymarket tokens resolved; skipping WS connect")
                return

            await self._ws_loop(list(self._local_books.keys()))
        finally:
            self._stop_event.set()
            refresh_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await refresh_task
            await snapshot_task
