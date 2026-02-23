package com.crypto.domain;

public record Summary(
        String symbol, String interval, long timestamp,
        int maBuy, int maSell, int maNeutral, String maOverall,
        int oscBuy, int oscSell, int oscNeutral, String oscOverall,
        String overall) {}
