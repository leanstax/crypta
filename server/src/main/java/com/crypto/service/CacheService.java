package com.crypto.service;

import com.crypto.domain.*;
import com.crypto.repository.IndicatorRepository;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

@Service
public class CacheService {

    private static final List<String> INTERVALS = List.of("1h", "4h", "1d");
    private static final DateTimeFormatter ISO_FMT = DateTimeFormatter.ISO_INSTANT;

    private final IndicatorRepository repository;
    private final Map<String, AnalysisResult> cache = new ConcurrentHashMap<>();
    private volatile Instant lastSync;

    public CacheService(IndicatorRepository repository) {
        this.repository = repository;
    }

    @Scheduled(fixedRateString = "${cache.sync.interval:30000}")
    public void sync() {
        List<String> symbols = repository.findAllSymbols();
        for (String symbol : symbols) {
            for (String interval : INTERVALS) {
                var indicators = repository.findLatestIndicators(symbol, interval);
                var summary = repository.findLatestSummary(symbol, interval);
                if (summary == null || indicators.isEmpty()) {
                    continue;
                }
                Double price = repository.findLatestClosePrice(symbol, interval);
                AnalysisResult result = buildResult(symbol, interval, indicators, summary, price);
                cache.put(symbol + ":" + interval, result);
            }
        }
        lastSync = Instant.now();
    }

    public AnalysisResult get(String symbol, String interval) {
        return cache.get(symbol + ":" + interval);
    }

    public List<String> getSymbols() {
        return cache.keySet().stream()
                .map(key -> key.split(":")[0])
                .distinct()
                .sorted()
                .toList();
    }

    public Instant getLastSync() {
        return lastSync;
    }

    private AnalysisResult buildResult(String symbol, String interval,
                                       List<Indicator> indicators, Summary summary, Double closePrice) {
        // Partition indicators into MAs and oscillators
        List<MovingAverageResult> mas = new ArrayList<>();
        List<OscillatorResult> oscs = new ArrayList<>();

        // Group MA indicators by period: SMA(N) + EMA(N)
        Map<Integer, Double> smaMap = new LinkedHashMap<>();
        Map<Integer, String> smaSignalMap = new LinkedHashMap<>();
        Map<Integer, Double> emaMap = new LinkedHashMap<>();
        Map<Integer, String> emaSignalMap = new LinkedHashMap<>();

        for (Indicator ind : indicators) {
            String name = ind.name();
            if (name.startsWith("SMA_")) {
                int period = Integer.parseInt(name.substring(4));
                smaMap.put(period, ind.value());
                smaSignalMap.put(period, ind.signal());
            } else if (name.startsWith("EMA_")) {
                int period = Integer.parseInt(name.substring(4));
                emaMap.put(period, ind.value());
                emaSignalMap.put(period, ind.signal());
            } else {
                oscs.add(new OscillatorResult(name, ind.value(), ind.signal()));
            }
        }

        // Build MA results for each period
        Set<Integer> allPeriods = new TreeSet<>();
        allPeriods.addAll(smaMap.keySet());
        allPeriods.addAll(emaMap.keySet());
        for (int period : allPeriods) {
            mas.add(new MovingAverageResult(
                    period,
                    smaMap.get(period),
                    smaSignalMap.get(period),
                    emaMap.get(period),
                    emaSignalMap.get(period)));
        }

        // Use the max timestamp from indicators as the analysis timestamp
        long ts = indicators.stream().mapToLong(Indicator::timestamp).max().orElse(0);
        String timestamp = Instant.ofEpochMilli(ts).atOffset(ZoneOffset.UTC).format(ISO_FMT);

        double price = closePrice != null ? closePrice : 0.0;

        SignalSummary maSummary = new SignalSummary(
                summary.maBuy(), summary.maSell(), summary.maNeutral(), summary.maOverall());
        SignalSummary oscSummary = new SignalSummary(
                summary.oscBuy(), summary.oscSell(), summary.oscNeutral(), summary.oscOverall());
        SignalSummary overall = new SignalSummary(
                summary.maBuy() + summary.oscBuy(),
                summary.maSell() + summary.oscSell(),
                summary.maNeutral() + summary.oscNeutral(),
                summary.overall());

        return new AnalysisResult(symbol, interval, price, timestamp, mas, maSummary, oscs, oscSummary, overall);
    }

}
