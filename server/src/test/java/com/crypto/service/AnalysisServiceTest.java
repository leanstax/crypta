package com.crypto.service;

import com.crypto.domain.*;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.time.Instant;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class AnalysisServiceTest {

    @Mock
    private CacheService cacheService;

    private AnalysisService analysisService;

    private static final AnalysisResult SAMPLE_RESULT = new AnalysisResult(
            "BTCUSDT", "1h", 65068.60, "2026-02-23T05:00:00Z",
            List.of(new MovingAverageResult(10, 66108.67, "Sell", 65807.70, "Sell")),
            new SignalSummary(1, 11, 0, "Strong Sell"),
            List.of(new OscillatorResult("RSI(14)", 27.79, "Buy")),
            new SignalSummary(1, 1, 1, "Neutral"),
            new SignalSummary(2, 12, 1, "Strong Sell"));

    @BeforeEach
    void setUp() {
        analysisService = new AnalysisService(cacheService);
    }

    @Test
    void getAnalysisDelegatesToCache() {
        when(cacheService.get("BTCUSDT", "1h")).thenReturn(SAMPLE_RESULT);

        AnalysisResult result = analysisService.getAnalysis("BTCUSDT", "1h");
        assertThat(result).isEqualTo(SAMPLE_RESULT);
    }

    @Test
    void getAnalysisReturnsNullWhenNotCached() {
        when(cacheService.get("UNKNOWN", "1h")).thenReturn(null);

        assertThat(analysisService.getAnalysis("UNKNOWN", "1h")).isNull();
    }

    @Test
    void getSymbolsDelegatesToCache() {
        when(cacheService.getSymbols()).thenReturn(List.of("BTCUSDT", "ETHUSDT"));

        assertThat(analysisService.getSymbols()).containsExactly("BTCUSDT", "ETHUSDT");
    }

    @Test
    void getHealthReturnsStatusAndLastSync() {
        Instant now = Instant.parse("2026-02-23T05:00:00Z");
        when(cacheService.getLastSync()).thenReturn(now);

        Map<String, Object> health = analysisService.getHealth();
        assertThat(health).containsEntry("status", "ok");
        assertThat(health).containsEntry("last_sync", now.toString());
    }

    @Test
    void getHealthHandlesNullLastSync() {
        when(cacheService.getLastSync()).thenReturn(null);

        Map<String, Object> health = analysisService.getHealth();
        assertThat(health).containsEntry("status", "ok");
        assertThat(health).containsEntry("last_sync", null);
    }
}
