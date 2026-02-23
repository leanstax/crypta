package com.crypto.controller;

import com.crypto.domain.*;
import com.crypto.service.AnalysisService;
import org.junit.jupiter.api.Test;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;
import java.util.LinkedHashMap;
import java.util.Map;

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(AnalysisController.class)
@Import(AnalysisControllerTest.TestConfig.class)
class AnalysisControllerTest {

    static class TestConfig {
        @Bean
        MeterRegistry meterRegistry() {
            return new SimpleMeterRegistry();
        }
    }

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private AnalysisService analysisService;

    private static final AnalysisResult SAMPLE = new AnalysisResult(
            "BTCUSDT", "1h", 65068.60, "2026-02-23T05:00:00Z",
            List.of(new MovingAverageResult(10, 66108.67, "Sell", 65807.70, "Sell")),
            new SignalSummary(1, 11, 0, "Strong Sell"),
            List.of(new OscillatorResult("RSI(14)", 27.79, "Buy")),
            new SignalSummary(1, 1, 1, "Neutral"),
            new SignalSummary(2, 12, 1, "Strong Sell"));

    @Test
    void getSymbols() throws Exception {
        when(analysisService.getSymbols()).thenReturn(List.of("BTCUSDT", "ETHUSDT"));

        mockMvc.perform(get("/api/symbols"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.symbols").isArray())
                .andExpect(jsonPath("$.symbols[0]").value("BTCUSDT"))
                .andExpect(jsonPath("$.symbols[1]").value("ETHUSDT"));
    }

    @Test
    void getAnalysis() throws Exception {
        when(analysisService.getAnalysis("BTCUSDT", "1h")).thenReturn(SAMPLE);

        mockMvc.perform(get("/api/analysis/BTCUSDT"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.symbol").value("BTCUSDT"))
                .andExpect(jsonPath("$.interval").value("1h"))
                .andExpect(jsonPath("$.price").value(65068.60))
                .andExpect(jsonPath("$.moving_averages").isArray())
                .andExpect(jsonPath("$.ma_summary.overall").value("Strong Sell"))
                .andExpect(jsonPath("$.oscillators").isArray())
                .andExpect(jsonPath("$.osc_summary.overall").value("Neutral"))
                .andExpect(jsonPath("$.overall.overall").value("Strong Sell"));
    }

    @Test
    void getAnalysisWithInterval() throws Exception {
        when(analysisService.getAnalysis("BTCUSDT", "4h")).thenReturn(SAMPLE);

        mockMvc.perform(get("/api/analysis/BTCUSDT").param("interval", "4h"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.symbol").value("BTCUSDT"));
    }

    @Test
    void getAnalysisNotFound() throws Exception {
        when(analysisService.getAnalysis("UNKNOWN", "1h")).thenReturn(null);

        mockMvc.perform(get("/api/analysis/UNKNOWN"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.error").value("symbol not found"));
    }

    @Test
    void getSummary() throws Exception {
        when(analysisService.getAnalysis("BTCUSDT", "1h")).thenReturn(SAMPLE);

        mockMvc.perform(get("/api/analysis/BTCUSDT/summary"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.symbol").value("BTCUSDT"))
                .andExpect(jsonPath("$.price").value(65068.60))
                .andExpect(jsonPath("$.overall.overall").value("Strong Sell"));
    }

    @Test
    void getSummaryNotFound() throws Exception {
        when(analysisService.getAnalysis("UNKNOWN", "1h")).thenReturn(null);

        mockMvc.perform(get("/api/analysis/UNKNOWN/summary"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.error").value("symbol not found"));
    }

    @Test
    void health() throws Exception {
        Map<String, Object> healthMap = new LinkedHashMap<>();
        healthMap.put("status", "ok");
        healthMap.put("last_sync", "2026-02-23T05:00:00Z");
        when(analysisService.getHealth()).thenReturn(healthMap);

        mockMvc.perform(get("/api/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("ok"))
                .andExpect(jsonPath("$.last_sync").value("2026-02-23T05:00:00Z"));
    }
}
