package com.crypto.domain;

import com.fasterxml.jackson.annotation.JsonProperty;

public record MovingAverageResult(
        int period,
        Double sma,
        @JsonProperty("sma_signal") String smaSignal,
        Double ema,
        @JsonProperty("ema_signal") String emaSignal) {}
