package com.crypto.domain;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

public record AnalysisResult(
        String symbol,
        String interval,
        double price,
        String timestamp,
        @JsonProperty("moving_averages") List<MovingAverageResult> movingAverages,
        @JsonProperty("ma_summary") SignalSummary maSummary,
        List<OscillatorResult> oscillators,
        @JsonProperty("osc_summary") SignalSummary oscSummary,
        SignalSummary overall) {}
