package com.crypto.service;

import com.crypto.domain.AnalysisResult;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class AnalysisService {

    private final CacheService cacheService;

    public AnalysisService(CacheService cacheService) {
        this.cacheService = cacheService;
    }

    public AnalysisResult getAnalysis(String symbol, String interval) {
        return cacheService.get(symbol, interval);
    }

    public List<String> getSymbols() {
        return cacheService.getSymbols();
    }

    public Map<String, Object> getHealth() {
        Map<String, Object> health = new LinkedHashMap<>();
        health.put("status", "ok");
        Instant lastSync = cacheService.getLastSync();
        health.put("last_sync", lastSync != null ? lastSync.toString() : null);
        return health;
    }
}
