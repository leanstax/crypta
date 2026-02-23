"""Configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


# Default retention per interval (in seconds)
_DEFAULT_RETENTION: dict[str, int] = {
    "1m": 86_400,        # 1 day
    "5m": 259_200,       # 3 days
    "15m": 604_800,      # 7 days
    "1h": 2_592_000,     # 30 days
    "4h": 7_776_000,     # 90 days
    "1d": 31_536_000,    # 1 year
}


@dataclass
class Config:
    # Binance
    binance_base_url: str
    symbols: list[str]
    intervals: list[str]

    # S3 (LocalStack)
    s3_endpoint: str
    s3_bucket: str
    s3_access_key: str
    s3_secret_key: str

    # Redis
    redis_url: str

    # Postgres
    pg_dsn: str

    # Pushgateway
    pushgateway_url: str

    # Retention — seconds per interval
    retention: dict[str, int] = field(default_factory=lambda: dict(_DEFAULT_RETENTION))

    @classmethod
    def from_env(cls) -> Config:
        """Build Config from environment variables with local-dev defaults."""
        symbols_raw = os.environ.get("SYMBOLS", "BTCUSDT,ETHUSDT,PAXGUSDT")
        intervals_raw = os.environ.get("INTERVALS", "1h,4h,1d")

        return cls(
            binance_base_url=os.environ.get("BINANCE_BASE_URL", "https://api.binance.com"),
            symbols=[s.strip() for s in symbols_raw.split(",") if s.strip()],
            intervals=[i.strip() for i in intervals_raw.split(",") if i.strip()],
            s3_endpoint=os.environ.get("S3_ENDPOINT", "http://localhost:4566"),
            s3_bucket=os.environ.get("S3_BUCKET", "crypto-raw"),
            s3_access_key=os.environ.get("S3_ACCESS_KEY", "test"),
            s3_secret_key=os.environ.get("S3_SECRET_KEY", "test"),
            redis_url=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
            pg_dsn=os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/crypto"),
            pushgateway_url=os.environ.get("PUSHGATEWAY_URL", "http://localhost:9091"),
        )
