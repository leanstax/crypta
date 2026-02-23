package com.crypto.controller;

import com.crypto.domain.AnalysisResult;
import com.crypto.domain.SignalSummary;
import com.crypto.domain.SummaryResult;
import com.crypto.service.AnalysisService;
import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class AnalysisController {

    private final AnalysisService analysisService;
    private final MeterRegistry meterRegistry;

    public AnalysisController(AnalysisService analysisService, MeterRegistry meterRegistry) {
        this.analysisService = analysisService;
        this.meterRegistry = meterRegistry;
    }

    @GetMapping("/symbols")
    public Map<String, List<String>> getSymbols() {
        return Map.of("symbols", analysisService.getSymbols());
    }

    @GetMapping("/analysis/{symbol}")
    public ResponseEntity<?> getAnalysis(
            @PathVariable String symbol,
            @RequestParam(defaultValue = "1h") String interval) {

        Counter.builder("analysis.requests")
                .tag("symbol", symbol)
                .tag("interval", interval)
                .register(meterRegistry)
                .increment();

        AnalysisResult result = analysisService.getAnalysis(symbol, interval);
        if (result == null) {
            return ResponseEntity.status(404).body(Map.of("error", "symbol not found"));
        }
        return ResponseEntity.ok(result);
    }

    @GetMapping("/analysis/{symbol}/summary")
    public ResponseEntity<?> getSummary(
            @PathVariable String symbol,
            @RequestParam(defaultValue = "1h") String interval) {

        AnalysisResult result = analysisService.getAnalysis(symbol, interval);
        if (result == null) {
            return ResponseEntity.status(404).body(Map.of("error", "symbol not found"));
        }

        SummaryResult summary = new SummaryResult(
                result.symbol(), result.interval(), result.price(),
                result.timestamp(), result.overall());
        return ResponseEntity.ok(summary);
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return analysisService.getHealth();
    }
}
