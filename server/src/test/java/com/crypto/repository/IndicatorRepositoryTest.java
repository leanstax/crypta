package com.crypto.repository;

import com.crypto.domain.Indicator;
import com.crypto.domain.Summary;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.jdbc.JdbcTest;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

@JdbcTest
@ActiveProfiles("test")
@Import(IndicatorRepository.class)
class IndicatorRepositoryTest {

    @Autowired
    private JdbcTemplate jdbc;

    @Autowired
    private IndicatorRepository repository;

    @BeforeEach
    void setUp() {
        jdbc.execute("DELETE FROM indicators");
        jdbc.execute("DELETE FROM summaries");
        jdbc.execute("DELETE FROM candles");

        // Insert test indicators
        jdbc.update("INSERT INTO indicators VALUES (?, ?, ?, ?, ?, ?)",
                "BTCUSDT", "1h", 1700000000000L, "SMA_10", 66108.67, "Sell");
        jdbc.update("INSERT INTO indicators VALUES (?, ?, ?, ?, ?, ?)",
                "BTCUSDT", "1h", 1700000000000L, "EMA_10", 65807.70, "Sell");
        jdbc.update("INSERT INTO indicators VALUES (?, ?, ?, ?, ?, ?)",
                "BTCUSDT", "1h", 1700000000000L, "RSI(14)", 27.79, "Buy");

        // Older timestamp — should not be returned by findLatest
        jdbc.update("INSERT INTO indicators VALUES (?, ?, ?, ?, ?, ?)",
                "BTCUSDT", "1h", 1699999996400L, "SMA_10", 65000.00, "Sell");

        // Different symbol
        jdbc.update("INSERT INTO indicators VALUES (?, ?, ?, ?, ?, ?)",
                "ETHUSDT", "1h", 1700000000000L, "SMA_10", 2200.00, "Buy");

        // Insert test candles
        jdbc.update("INSERT INTO candles VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                "BTCUSDT", "1h", 1700000000000L, 65000.00, 66500.00, 64800.00, 65068.60, 1234.56);
        jdbc.update("INSERT INTO candles VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                "ETHUSDT", "1h", 1700000000000L, 2100.00, 2250.00, 2050.00, 2180.50, 5678.90);

        // Insert test summaries
        jdbc.update("INSERT INTO summaries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                "BTCUSDT", "1h", 1700000000000L,
                1, 11, 0, "Strong Sell",
                1, 1, 1, "Neutral",
                "Strong Sell");
        jdbc.update("INSERT INTO summaries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                "ETHUSDT", "1h", 1700000000000L,
                6, 3, 3, "Buy",
                2, 0, 1, "Buy",
                "Buy");
    }

    @Test
    void findAllSymbols() {
        List<String> symbols = repository.findAllSymbols();
        assertThat(symbols).containsExactly("BTCUSDT", "ETHUSDT");
    }

    @Test
    void findLatestIndicators() {
        List<Indicator> indicators = repository.findLatestIndicators("BTCUSDT", "1h");
        assertThat(indicators).hasSize(3);
        assertThat(indicators).extracting(Indicator::name)
                .containsExactly("EMA_10", "RSI(14)", "SMA_10");
    }

    @Test
    void findLatestIndicatorsIgnoresOlderTimestamp() {
        List<Indicator> indicators = repository.findLatestIndicators("BTCUSDT", "1h");
        assertThat(indicators).allSatisfy(i ->
                assertThat(i.timestamp()).isEqualTo(1700000000000L));
    }

    @Test
    void findLatestIndicatorsUnknownSymbol() {
        List<Indicator> indicators = repository.findLatestIndicators("UNKNOWN", "1h");
        assertThat(indicators).isEmpty();
    }

    @Test
    void findLatestSummary() {
        Summary summary = repository.findLatestSummary("BTCUSDT", "1h");
        assertThat(summary).isNotNull();
        assertThat(summary.maBuy()).isEqualTo(1);
        assertThat(summary.maSell()).isEqualTo(11);
        assertThat(summary.overall()).isEqualTo("Strong Sell");
    }

    @Test
    void findLatestSummaryUnknownSymbol() {
        Summary summary = repository.findLatestSummary("UNKNOWN", "1h");
        assertThat(summary).isNull();
    }

    @Test
    void findLatestClosePrice() {
        Double price = repository.findLatestClosePrice("BTCUSDT", "1h");
        assertThat(price).isEqualTo(65068.60);
    }

    @Test
    void findLatestClosePriceUnknownSymbol() {
        Double price = repository.findLatestClosePrice("UNKNOWN", "1h");
        assertThat(price).isNull();
    }
}
