"""Analyzer DI container — wires Redis, S3, IndicatorService, Postgres."""

from __future__ import annotations

import json
import logging

from config import Config
from internal.binance.model import Candle
from internal.storage.s3 import S3Client
from internal.db.pg import PgClient
from internal.pubsub.redis import RedisSubscriber
from internal.analysis.service import IndicatorService

logger = logging.getLogger(__name__)


class AnalyzerContainer:
    def __init__(self, config: Config):
        self.config = config
        self.redis = RedisSubscriber(config.redis_url)
        self.s3 = S3Client(config.s3_endpoint, config.s3_bucket, config.s3_access_key, config.s3_secret_key)
        self.indicator_service = IndicatorService()
        self.pg = PgClient(config.pg_dsn)

    def handle_event(self, event: dict):
        """Process a single candle.collected event."""
        try:
            self._process_event(event)
        except Exception:
            logger.exception("failed to process event: %s", event)

    def _process_event(self, event: dict):
        symbol = event["symbol"]
        interval = event["interval"]
        s3_key = event["s3_key"]

        # 1. Read raw candles from S3
        raw = self.s3.get(s3_key)
        candles = [Candle.from_dict(d) for d in json.loads(raw)]

        if not candles:
            logger.warning("empty candles symbol=%s interval=%s", symbol, interval)
            return

        # 2. Compute indicators
        result = self.indicator_service.analyze(candles)
        timestamp = result["timestamp"]

        # 3. Build indicator rows for PgClient
        indicators = []
        for ma in result["moving_averages"]:
            period = ma["period"]
            if ma["sma"] is not None:
                indicators.append({"name": f"SMA_{period}", "value": ma["sma"], "signal": ma["sma_signal"]})
            if ma["ema"] is not None:
                indicators.append({"name": f"EMA_{period}", "value": ma["ema"], "signal": ma["ema_signal"]})

        for osc in result["oscillators"]:
            if osc["value"] is not None:
                indicators.append({"name": osc["name"], "value": osc["value"], "signal": osc["signal"]})

        # 4. Upsert candles, indicators, summary
        candle_dicts = [c.to_dict() for c in candles]
        self.pg.upsert_candles(symbol, interval, candle_dicts)
        self.pg.upsert_indicators(symbol, interval, timestamp, indicators)

        ma_sum = result["ma_summary"]
        osc_sum = result["osc_summary"]
        overall_sum = result["overall"]
        self.pg.upsert_summary(symbol, interval, timestamp, {
            "ma_buy": ma_sum["buy"],
            "ma_sell": ma_sum["sell"],
            "ma_neutral": ma_sum["neutral"],
            "ma_overall": ma_sum["overall"],
            "osc_buy": osc_sum["buy"],
            "osc_sell": osc_sum["sell"],
            "osc_neutral": osc_sum["neutral"],
            "osc_overall": osc_sum["overall"],
            "overall": overall_sum["overall"],
        })

        logger.info("analyzed symbol=%s interval=%s indicators=%d timestamp=%d",
                    symbol, interval, len(indicators), timestamp)

    def run(self):
        """Subscribe to Redis candle.collected, blocks forever calling handle_event."""
        logger.info("analyzer starting, subscribing to candle.collected")
        self.redis.subscribe("candle.collected", self.handle_event)
