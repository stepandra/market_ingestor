import sys
import asyncio
import structlog
import logging
import uvloop
from config import Settings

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
    
    logger.info("Starting market-ingestor", 
                version="0.1.0", 
                questdb_host=settings.questdb_host)
    
    # Keep the loop running for now
    try:
        while True:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        logger.info("Shutting down...")

if __name__ == "__main__":
    uvloop.install()
    asyncio.run(main())
