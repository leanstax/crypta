package com.crypto.repository;

import com.crypto.domain.Indicator;
import com.crypto.domain.Summary;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public class IndicatorRepository {

    private final JdbcTemplate jdbc;

    public IndicatorRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<String> findAllSymbols() {
        return jdbc.queryForList(
                "SELECT DISTINCT symbol FROM summaries ORDER BY symbol",
                String.class);
    }

    public List<Indicator> findLatestIndicators(String symbol, String interval) {
        return jdbc.query(
                """
                SELECT symbol, "interval", "timestamp", name, "value", signal
                FROM indicators
                WHERE symbol = ? AND "interval" = ? AND "timestamp" = (
                    SELECT MAX("timestamp") FROM indicators WHERE symbol = ? AND "interval" = ?
                )
                ORDER BY name
                """,
                (rs, rowNum) -> new Indicator(
                        rs.getString("symbol"),
                        rs.getString("interval"),
                        rs.getLong("timestamp"),
                        rs.getString("name"),
                        rs.getDouble("value"),
                        rs.getString("signal")),
                symbol, interval, symbol, interval);
    }

    public Summary findLatestSummary(String symbol, String interval) {
        var results = jdbc.query(
                """
                SELECT * FROM summaries
                WHERE symbol = ? AND "interval" = ? AND "timestamp" = (
                    SELECT MAX("timestamp") FROM summaries WHERE symbol = ? AND "interval" = ?
                )
                """,
                (rs, rowNum) -> new Summary(
                        rs.getString("symbol"),
                        rs.getString("interval"),
                        rs.getLong("timestamp"),
                        rs.getInt("ma_buy"),
                        rs.getInt("ma_sell"),
                        rs.getInt("ma_neutral"),
                        rs.getString("ma_overall"),
                        rs.getInt("osc_buy"),
                        rs.getInt("osc_sell"),
                        rs.getInt("osc_neutral"),
                        rs.getString("osc_overall"),
                        rs.getString("overall")),
                symbol, interval, symbol, interval);
        return results.isEmpty() ? null : results.get(0);
    }

    public Double findLatestClosePrice(String symbol, String interval) {
        var results = jdbc.queryForList(
                """
                SELECT "close" FROM candles
                WHERE symbol = ? AND "interval" = ? AND "timestamp" = (
                    SELECT MAX("timestamp") FROM candles WHERE symbol = ? AND "interval" = ?
                )
                """,
                Double.class,
                symbol, interval, symbol, interval);
        return results.isEmpty() ? null : results.get(0);
    }
}
