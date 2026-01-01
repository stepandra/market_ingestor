from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode

DEFAULT_POLYMARKET_HOST = "https://clob.polymarket.com"
DEFAULT_POLYMARKET_WS_URL = "wss://ws-clob.polymarket.com/ws/market"


class Settings(BaseSettings):
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    questdb_host: str = Field(default="127.0.0.1", env="QUESTDB_HOST")
    questdb_port: int = Field(default=9000, env="QUESTDB_PORT")
    questdb_ilp_port: int = Field(default=9009, env="QUESTDB_ILP_PORT")
    questdb_protocol_version: int = Field(default=2, env="QUESTDB_PROTOCOL_VERSION")
    ingest_enabled: bool = Field(default=True, env="INGEST_ENABLED")
    ingest_exchange: str = Field(default="MOCK", env="INGEST_EXCHANGE")
    ingest_pairs: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["BTC-USD"], env="INGEST_PAIRS"
    )
    ingest_depth_levels: int = Field(default=10, env="INGEST_DEPTH_LEVELS")
    ingest_interval_ms: int = Field(default=200, env="INGEST_INTERVAL_MS")
    ingest_include_trades: bool = Field(default=True, env="INGEST_INCLUDE_TRADES")
    ingest_trade_ratio: float = Field(default=0.25, env="INGEST_TRADE_RATIO")
    polymarket_host: str = Field(default=DEFAULT_POLYMARKET_HOST, env="POLYMARKET_HOST")
    polymarket_ws_url: str = Field(
        default=DEFAULT_POLYMARKET_WS_URL,
        env="POLYMARKET_WS_URL",
    )
    polymarket_key: str = Field(default="", env="POLYMARKET_KEY")
    polymarket_chain_id: int = Field(default=137, env="POLYMARKET_CHAIN_ID")
    polymarket_markets: Annotated[list[str], NoDecode] = Field(
        default_factory=list, env="POLYMARKET_MARKETS"
    )
    polymarket_token_ids: Annotated[list[str], NoDecode] = Field(
        default_factory=list, env="POLYMARKET_TOKEN_IDS"
    )
    polymarket_assets: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["BTC", "ETH", "SOL", "XRP"],
        env="POLYMARKET_ASSETS",
    )
    polymarket_intervals: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["15m", "1h", "4h"],
        env="POLYMARKET_INTERVALS",
    )
    polymarket_lookahead_steps: int = Field(default=8, env="POLYMARKET_LOOKAHEAD_STEPS")
    polymarket_refresh_interval_ms: int = Field(
        default=60000, env="POLYMARKET_REFRESH_INTERVAL_MS"
    )
    polymarket_depth_limit: int = Field(default=50, env="POLYMARKET_DEPTH_LIMIT")
    polymarket_snapshot_interval_ms: int = Field(
        default=100,
        env="POLYMARKET_SNAPSHOT_INTERVAL_MS",
    )

    @field_validator(
        "ingest_pairs",
        "polymarket_markets",
        "polymarket_token_ids",
        "polymarket_assets",
        "polymarket_intervals",
        mode="before",
    )
    @classmethod
    def parse_csv_list(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("polymarket_host", "polymarket_ws_url", mode="before")
    @classmethod
    def ensure_polymarket_defaults(cls, value, info):
        if value is None:
            value = ""
        if isinstance(value, str) and not value.strip():
            if info.field_name == "polymarket_host":
                return DEFAULT_POLYMARKET_HOST
            if info.field_name == "polymarket_ws_url":
                return DEFAULT_POLYMARKET_WS_URL
        return value

    class Config:
        env_file = ".env"
