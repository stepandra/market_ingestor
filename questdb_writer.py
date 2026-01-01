import time
from typing import Any, Dict

import numpy as np
import structlog
from questdb.ingress import IngressError, Protocol, Sender, TimestampNanos

logger = structlog.get_logger()


class QuestDBWriter:
    def __init__(
        self,
        host: str,
        port: int,
        protocol: Protocol = Protocol.Tcp,
        protocol_version: int | None = 2,
    ):
        self.host = host
        self.port = port
        self.protocol = protocol
        self.protocol_version = protocol_version
        self._sender: Sender | None = None
        self._connected = False

    async def connect(self):
        if self._connected:
            return

        try:
            self._sender = Sender(
                self.protocol,
                self.host,
                self.port,
                protocol_version=self.protocol_version,
            )
            self._sender.establish()
            self._connected = True
            logger.info(
                "Connected to QuestDB ILP",
                host=self.host,
                port=self.port,
                protocol=self.protocol.tag,
                protocol_version=self.protocol_version,
            )
        except IngressError as exc:
            logger.error(
                "Failed to connect to QuestDB",
                error=str(exc),
                code=getattr(exc, "code", None),
            )
            self._connected = False
            raise

    def _normalize_columns(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        normalized: Dict[str, Any] = {}
        for key, value in fields.items():
            if isinstance(value, np.ndarray):
                normalized[key] = value
                continue
            if isinstance(value, (list, tuple)):
                normalized[key] = np.asarray(value, dtype=float)
                continue
            normalized[key] = value
        return normalized

    async def send_line(
        self, table: str, tags: dict, fields: dict, timestamp: int = None
    ):
        """
        Sends a single row via QuestDB ILP Sender.
        """
        if not self._connected:
            await self.connect()

        if timestamp is None:
            timestamp = int(time.time() * 1e9)

        columns = self._normalize_columns(fields)

        try:
            self._sender.row(
                table,
                symbols=tags or None,
                columns=columns or None,
                at=TimestampNanos(timestamp),
            )
            self._sender.flush()
        except IngressError as exc:
            logger.error(
                "Failed to send data", error=str(exc), code=getattr(exc, "code", None)
            )
            self._connected = False
            if self._sender:
                try:
                    self._sender.close()
                except Exception:
                    pass
            raise

    async def close(self):
        if self._sender:
            try:
                self._sender.flush()
                self._sender.close()
            except Exception:
                pass
            self._connected = False
            logger.info("Disconnected from QuestDB")
