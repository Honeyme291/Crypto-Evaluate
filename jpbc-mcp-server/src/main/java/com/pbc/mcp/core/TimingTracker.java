package com.pbc.mcp.core;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

public class TimingTracker {

    private final Map<String, Long> operationCounts = new ConcurrentHashMap<>();
    private final Map<String, Long> totalNanos = new ConcurrentHashMap<>();
    private long lastOperationNanos = 0;

    public void record(String operationName, long nanos) {
        operationCounts.merge(operationName, 1L, Long::sum);
        totalNanos.merge(operationName, nanos, Long::sum);
        lastOperationNanos = nanos;
    }

    public Map<String, Object> getTimingData() {
        Map<String, Object> result = new LinkedHashMap<>();
        Map<String, Object> operations = new LinkedHashMap<>();
        long grandTotal = 0;

        for (String op : totalNanos.keySet()) {
            long total = totalNanos.getOrDefault(op, 0L);
            long count = operationCounts.getOrDefault(op, 0L);
            double avgMs = count > 0 ? (total / (double) count) / 1_000_000.0 : 0;
            double totalMs = total / 1_000_000.0;
            Map<String, Object> detail = new LinkedHashMap<>();
            detail.put("count", count);
            detail.put("total_ms", Math.round(totalMs * 10000.0) / 10000.0);
            detail.put("avg_ms", Math.round(avgMs * 10000.0) / 10000.0);
            operations.put(op, detail);
            grandTotal += total;
        }

        result.put("operations", operations);
        result.put("total_ms", Math.round((grandTotal / 1_000_000.0) * 10000.0) / 10000.0);
        result.put("last_operation_ms", Math.round((lastOperationNanos / 1_000_000.0) * 10000.0) / 10000.0);
        return result;
    }

    public void reset() {
        operationCounts.clear();
        totalNanos.clear();
        lastOperationNanos = 0;
    }
}
