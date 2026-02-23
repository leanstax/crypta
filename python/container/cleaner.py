"""Cleaner DI container — wires S3, Postgres and purges expired data."""

from __future__ import annotations

import logging
import time

from config import Config
from internal.storage.s3 import S3Client
from internal.db.pg import PgClient

logger = logging.getLogger(__name__)

MAX_RETRIES = 10
RETRY_DELAY = 5  # seconds


class CleanerContainer:
    def __init__(self, config: Config):
        self.config = config
        self.s3 = S3Client(config.s3_endpoint, config.s3_bucket, config.s3_access_key, config.s3_secret_key)
        self.pg = PgClient(config.pg_dsn)

    def run(self):
        """Purge expired data from S3 and Postgres per retention policy. Exits after one pass."""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self._clean_all()
                return
            except Exception:
                if attempt == MAX_RETRIES:
                    logger.exception("cleaner failed after %d attempts", MAX_RETRIES)
                    raise
                logger.warning("cleaner attempt %d/%d failed, retrying in %ds...",
                               attempt, MAX_RETRIES, RETRY_DELAY)
                time.sleep(RETRY_DELAY)

    def _clean_all(self):
        now_ms = int(time.time() * 1000)

        for interval, retention_secs in self.config.retention.items():
            cutoff_ms = now_ms - (retention_secs * 1000)

            # S3: list keys, filter by timestamp in key name, delete old ones
            s3_deleted = self._clean_s3(interval, cutoff_ms)

            # Postgres: delete old rows from all three tables
            pg_deleted = {}
            for table in ("candles", "indicators", "summaries"):
                pg_deleted[table] = self.pg.delete_before(table, interval, cutoff_ms)

            logger.info("cleaned interval=%s s3_deleted=%d pg_deleted=%s",
                        interval, s3_deleted, pg_deleted)

    def _clean_s3(self, interval: str, cutoff_ms: int) -> int:
        """Delete S3 objects older than cutoff. Returns count deleted."""
        # Keys look like: raw/{symbol}/{interval}/{timestamp_ms}.json
        # We need to list across all symbols for this interval
        all_keys = self.s3.list_keys(f"raw/")
        deleted = 0
        for key in all_keys:
            parts = key.split("/")
            # raw/{symbol}/{interval}/{ts}.json
            if len(parts) != 4:
                continue
            key_interval = parts[2]
            if key_interval != interval:
                continue
            try:
                ts = int(parts[3].replace(".json", ""))
            except ValueError:
                continue
            if ts < cutoff_ms:
                self.s3.delete(key)
                deleted += 1
        return deleted
