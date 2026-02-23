package com.crypto.domain;

public record Indicator(String symbol, String interval, long timestamp, String name, double value, String signal) {}
