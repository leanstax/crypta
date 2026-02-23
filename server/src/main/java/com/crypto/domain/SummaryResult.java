package com.crypto.domain;

public record SummaryResult(String symbol, String interval, double price, String timestamp, SignalSummary overall) {}
