"""Collector DI container — wires Binance, S3, Redis and runs collection."""

from __future__ import annotations

import json
import logging
import time

from config import Config
from internal.binance.client import BinanceClient
from internal.storage.s3 import S3Client
from internal.pubsub.redis import RedisPublisher

logger = logging.getLogger(__name__)

MAX_RETRIES = 10
RETRY_DELAY = 5  # seconds


class CollectorContainer:
    def __init__(self, config: Config):
        self.config = config
        self.binance = BinanceClient(config.binance_base_url)
        self.s3 = S3Client(config.s3_endpoint, config.s3_bucket, config.s3_access_key, config.s3_secret_key)
        self.redis = RedisPublisher(config.redis_url)

    def run(self):
        """Fetch klines for each (symbol, interval), dump to S3, publish event. Exits after one pass."""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self._collect_all()
                return
            except Exception:
                if attempt == MAX_RETRIES:
                    logger.exception("collector failed after %d attempts", MAX_RETRIES)
                    raise
                logger.warning("collector attempt %d/%d failed, retrying in %ds...",
                               attempt, MAX_RETRIES, RETRY_DELAY)
                time.sleep(RETRY_DELAY)

    def _collect_all(self):
        for symbol in self.config.symbols:
            for interval in self.config.intervals:
                candles = self.binance.fetch_klines(symbol, interval)
                data = json.dumps([c.to_dict() for c in candles])
                s3_key = self.s3.put(data, symbol, interval)
                self.redis.publish("candle.collected", {
                    "symbol": symbol,
                    "interval": interval,
                    "s3_key": s3_key,
                })
                logger.info("collected symbol=%s interval=%s candles=%d s3_key=%s",
                            symbol, interval, len(candles), s3_key)
