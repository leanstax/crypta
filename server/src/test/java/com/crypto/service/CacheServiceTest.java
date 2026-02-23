package com.crypto.service;

import com.crypto.domain.AnalysisResult;
import com.crypto.domain.Indicator;
import com.crypto.domain.Summary;
import com.crypto.repository.IndicatorRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class CacheServiceTest {

    @Mock
    private IndicatorRepository repository;

    private CacheService cacheService;

    @BeforeEach
    void setUp() {
        cacheService = new CacheService(repository);
    }

    @Test
    void syncPopulatesCache() {
        when(repository.findAllSymbols()).thenReturn(List.of("BTCUSDT"));
        // Default: return empty for any symbol+interval
        lenient().when(repository.findLatestIndicators(anyString(), anyString())).thenReturn(List.of());
        lenient().when(repository.findLatestSummary(anyString(), anyString())).thenReturn(null);
        lenient().when(repository.findLatestClosePrice(anyString(), anyString())).thenReturn(null);
        // Override for the specific case we care about
        when(repository.findLatestIndicators("BTCUSDT", "1h")).thenReturn(List.of(
                new Indicator("BTCUSDT", "1h", 1700000000000L, "SMA_10", 66108.67, "Sell"),
                new Indicator("BTCUSDT", "1h", 1700000000000L, "EMA_10", 65807.70, "Sell"),
                new Indicator("BTCUSDT", "1h", 1700000000000L, "RSI(14)", 27.79, "Buy")
        ));
        when(repository.findLatestClosePrice("BTCUSDT", "1h")).thenReturn(65068.60);
        when(repository.findLatestSummary("BTCUSDT", "1h")).thenReturn(
                new Summary("BTCUSDT", "1h", 1700000000000L,
                        1, 11, 0, "Strong Sell",
                        1, 1, 1, "Neutral",
                        "Strong Sell"));

        cacheService.sync();

        AnalysisResult result = cacheService.get("BTCUSDT", "1h");
        assertThat(result).isNotNull();
        assertThat(result.symbol()).isEqualTo("BTCUSDT");
        assertThat(result.price()).isEqualTo(65068.60);
        assertThat(result.movingAverages()).hasSize(1); // SMA_10+EMA_10 grouped
        assertThat(result.oscillators()).hasSize(1); // RSI(14)
    }

    @Test
    void getReturnsNullForUnknownSymbol() {
        assertThat(cacheService.get("UNKNOWN", "1h")).isNull();
    }

    @Test
    void getSymbolsReturnsDistinctSorted() {
        when(repository.findAllSymbols()).thenReturn(List.of("ETHUSDT", "BTCUSDT"));
        lenient().when(repository.findLatestIndicators(anyString(), anyString())).thenReturn(List.of());
        lenient().when(repository.findLatestSummary(anyString(), anyString())).thenReturn(null);
        lenient().when(repository.findLatestClosePrice(anyString(), anyString())).thenReturn(null);
        when(repository.findLatestIndicators("BTCUSDT", "1h")).thenReturn(List.of(
                new Indicator("BTCUSDT", "1h", 1700000000000L, "SMA_10", 66108.67, "Sell")));
        when(repository.findLatestSummary("BTCUSDT", "1h")).thenReturn(
                new Summary("BTCUSDT", "1h", 1700000000000L, 0, 1, 0, "Sell", 0, 0, 0, "Neutral", "Sell"));
        when(repository.findLatestIndicators("ETHUSDT", "1h")).thenReturn(List.of(
                new Indicator("ETHUSDT", "1h", 1700000000000L, "SMA_10", 2200.0, "Buy")));
        when(repository.findLatestSummary("ETHUSDT", "1h")).thenReturn(
                new Summary("ETHUSDT", "1h", 1700000000000L, 1, 0, 0, "Buy", 0, 0, 0, "Neutral", "Buy"));

        cacheService.sync();

        assertThat(cacheService.getSymbols()).containsExactly("BTCUSDT", "ETHUSDT");
    }

    @Test
    void lastSyncUpdatedAfterSync() {
        when(repository.findAllSymbols()).thenReturn(List.of());

        assertThat(cacheService.getLastSync()).isNull();
        cacheService.sync();
        assertThat(cacheService.getLastSync()).isNotNull();
    }
}
