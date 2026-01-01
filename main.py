import asyncio
import logging
import signal
import sys

import structlog
import uvloop

from config import Settings
from ingest_worker import IngestWorker
from polymarket_ingest_worker import PolymarketIngestWorker
from questdb_writer import QuestDBWriter


def setup_logging(log_level: str):
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


async def main():
    settings = Settings()
    setup_logging(settings.log_level)
    logger = structlog.get_logger()

    logger.info(
        "Starting market-ingestor", version="0.1.0", questdb_host=settings.questdb_host
    )

    if not settings.ingest_enabled:
        logger.info("Ingest disabled via config")
        try:
            while True:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            logger.info("Shutting down...")
        return

    writer = QuestDBWriter(
        settings.questdb_host,
        settings.questdb_ilp_port,
        protocol_version=settings.questdb_protocol_version,
    )
    await writer.connect()

    if settings.ingest_exchange.lower() == "polymarket":
        if (
            not settings.polymarket_markets
            and not settings.polymarket_token_ids
            and not settings.polymarket_assets
        ):
            logger.error(
                "Polymarket ingest requires POLYMARKET_MARKETS, POLYMARKET_TOKEN_IDS, or POLYMARKET_ASSETS"
            )
            await writer.close()
            return

        worker = PolymarketIngestWorker(
            writer=writer,
            host=settings.polymarket_host,
            ws_url=settings.polymarket_ws_url,
            api_key=settings.polymarket_key,
            chain_id=settings.polymarket_chain_id,
            markets=settings.polymarket_markets,
            token_ids=settings.polymarket_token_ids,
            assets=settings.polymarket_assets,
            intervals=settings.polymarket_intervals,
            lookahead_steps=settings.polymarket_lookahead_steps,
            refresh_interval_ms=settings.polymarket_refresh_interval_ms,
            depth_limit=settings.polymarket_depth_limit,
            snapshot_interval_ms=settings.polymarket_snapshot_interval_ms,
        )
    else:
        worker = IngestWorker(
            writer=writer,
            exchange=settings.ingest_exchange,
            pairs=settings.ingest_pairs,
            depth_levels=settings.ingest_depth_levels,
            interval_ms=settings.ingest_interval_ms,
            include_trades=settings.ingest_include_trades,
            trade_ratio=settings.ingest_trade_ratio,
        )

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    def _handle_signal(signum, frame):
        loop.call_soon_threadsafe(stop_event.set)

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _handle_signal)
        except (ValueError, AttributeError):
            pass

    worker_task = asyncio.create_task(worker.run())
    try:
        await stop_event.wait()
    except asyncio.CancelledError:
        pass
    finally:
        worker.stop()
        await worker_task
        await writer.close()
        logger.info("Shutting down...")


if __name__ == "__main__":
    uvloop.install()
    asyncio.run(main())
