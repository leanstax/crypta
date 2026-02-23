"""Postgres client for candles, indicators, and summaries tables."""

from __future__ import annotations

from typing import Optional

import psycopg2
import psycopg2.extras


class PgClient:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def _conn(self):
        return psycopg2.connect(self.dsn)

    def upsert_candles(self, symbol: str, interval: str, candles: list[dict]) -> int:
        """INSERT ... ON CONFLICT DO UPDATE. Returns rows affected."""
        if not candles:
            return 0
        sql = """
            INSERT INTO candles (symbol, interval, timestamp, open, high, low, close, volume)
            VALUES (%(symbol)s, %(interval)s, %(timestamp)s, %(open)s, %(high)s, %(low)s, %(close)s, %(volume)s)
            ON CONFLICT (symbol, interval, timestamp)
            DO UPDATE SET open=EXCLUDED.open, high=EXCLUDED.high, low=EXCLUDED.low,
                         close=EXCLUDED.close, volume=EXCLUDED.volume
        """
        rows = [{"symbol": symbol, "interval": interval, **c} for c in candles]
        with self._conn() as conn:
            with conn.cursor() as cur:
                psycopg2.extras.execute_batch(cur, sql, rows)
                return cur.rowcount

    def upsert_indicators(self, symbol: str, interval: str, timestamp: int, indicators: list[dict]) -> int:
        """Upsert rows into indicators table. Each dict: {name, value, signal}."""
        if not indicators:
            return 0
        sql = """
            INSERT INTO indicators (symbol, interval, timestamp, name, value, signal)
            VALUES (%(symbol)s, %(interval)s, %(timestamp)s, %(name)s, %(value)s, %(signal)s)
            ON CONFLICT (symbol, interval, timestamp, name)
            DO UPDATE SET value=EXCLUDED.value, signal=EXCLUDED.signal
        """
        rows = [{"symbol": symbol, "interval": interval, "timestamp": timestamp, **ind} for ind in indicators]
        with self._conn() as conn:
            with conn.cursor() as cur:
                psycopg2.extras.execute_batch(cur, sql, rows)
                return cur.rowcount

    def upsert_summary(self, symbol: str, interval: str, timestamp: int, summary: dict) -> None:
        """Upsert a single row into summaries table."""
        sql = """
            INSERT INTO summaries (symbol, interval, timestamp,
                ma_buy, ma_sell, ma_neutral, ma_overall,
                osc_buy, osc_sell, osc_neutral, osc_overall, overall)
            VALUES (%(symbol)s, %(interval)s, %(timestamp)s,
                %(ma_buy)s, %(ma_sell)s, %(ma_neutral)s, %(ma_overall)s,
                %(osc_buy)s, %(osc_sell)s, %(osc_neutral)s, %(osc_overall)s, %(overall)s)
            ON CONFLICT (symbol, interval, timestamp)
            DO UPDATE SET
                ma_buy=EXCLUDED.ma_buy, ma_sell=EXCLUDED.ma_sell, ma_neutral=EXCLUDED.ma_neutral,
                ma_overall=EXCLUDED.ma_overall,
                osc_buy=EXCLUDED.osc_buy, osc_sell=EXCLUDED.osc_sell, osc_neutral=EXCLUDED.osc_neutral,
                osc_overall=EXCLUDED.osc_overall, overall=EXCLUDED.overall
        """
        params = {"symbol": symbol, "interval": interval, "timestamp": timestamp, **summary}
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)

    def delete_before(self, table: str, interval: str, cutoff_ts: int) -> int:
        """DELETE FROM table WHERE interval = %s AND timestamp < %s. Returns rows deleted."""
        allowed = {"candles", "indicators", "summaries"}
        if table not in allowed:
            raise ValueError(f"Invalid table: {table}")
        sql = f"DELETE FROM {table} WHERE interval = %s AND timestamp < %s"
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (interval, cutoff_ts))
                return cur.rowcount

    def get_symbols(self) -> list[str]:
        """SELECT DISTINCT symbol FROM summaries."""
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT DISTINCT symbol FROM summaries ORDER BY symbol")
                return [row[0] for row in cur.fetchall()]

    def get_latest_summary(self, symbol: str, interval: str) -> Optional[dict]:
        """Get most recent summary row for symbol+interval."""
        sql = """
            SELECT symbol, interval, timestamp,
                   ma_buy, ma_sell, ma_neutral, ma_overall,
                   osc_buy, osc_sell, osc_neutral, osc_overall, overall
            FROM summaries
            WHERE symbol = %s AND interval = %s
            ORDER BY timestamp DESC LIMIT 1
        """
        with self._conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql, (symbol, interval))
                row = cur.fetchone()
                return dict(row) if row else None

    def get_latest_indicators(self, symbol: str, interval: str) -> list[dict]:
        """Get all indicator rows for the latest timestamp for symbol+interval."""
        sql = """
            SELECT name, value, signal
            FROM indicators
            WHERE symbol = %s AND interval = %s
              AND timestamp = (
                  SELECT MAX(timestamp) FROM indicators
                  WHERE symbol = %s AND interval = %s
              )
            ORDER BY name
        """
        with self._conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql, (symbol, interval, symbol, interval))
                return [dict(row) for row in cur.fetchall()]
