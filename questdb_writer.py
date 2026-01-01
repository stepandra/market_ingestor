import asyncio
import structlog
import time

logger = structlog.get_logger()

class QuestDBWriter:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.reader = None
        self.writer = None
        self._connected = False

    async def connect(self):
        if self._connected:
            return
        
        try:
            self.reader, self.writer = await asyncio.open_connection(self.host, self.port)
            self._connected = True
            logger.info("Connected to QuestDB ILP", host=self.host, port=self.port)
        except Exception as e:
            logger.error("Failed to connect to QuestDB", error=str(e))
            self._connected = False
            raise

    async def send_line(self, table: str, tags: dict, fields: dict, timestamp: int = None):
        """
        Sends a single line of ILP data.
        Format: table_name,tag1=val1,tag2=val2 field1=val1,field2=val2 timestamp_ns
        """
        if not self._connected:
            await self.connect()

        if timestamp is None:
            # Current time in nanoseconds
            timestamp = int(time.time() * 1e9)

        # Construct ILP string
        # Tags are sorted by key
        tag_str = ",".join([f"{k}={v}" for k, v in sorted(tags.items())])
        if tag_str:
            tag_str = "," + tag_str

        # Fields
        field_parts = []
        for k, v in fields.items():
            if isinstance(v, str):
                field_parts.append(f'{k}="{v}"')
            elif isinstance(v, float):
                field_parts.append(f"{k}={v}")
            elif isinstance(v, int):
                field_parts.append(f"{k}={v}i")
            elif isinstance(v, bool):
                 field_parts.append(f"{k}={'t' if v else 'f'}")
            else:
                # Fallback for other types, e.g. arrays serialized as strings
                field_parts.append(f'{k}="{str(v)}"')
        
        field_str = ",".join(field_parts)
        
        line = f"{table}{tag_str} {field_str} {timestamp}\n"
        
        try:
            self.writer.write(line.encode('utf-8'))
            await self.writer.drain()
        except Exception as e:
            logger.error("Failed to send data", error=str(e))
            self._connected = False
            self.writer.close()
            try:
                await self.writer.wait_closed()
            except:
                pass
            raise

    async def close(self):
        if self.writer:
            try:
                self.writer.close()
                await self.writer.wait_closed()
            except Exception:
                pass
            self._connected = False
            logger.info("Disconnected from QuestDB")
