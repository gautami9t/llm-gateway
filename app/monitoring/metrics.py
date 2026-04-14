import time
from collections import deque
from dataclasses import dataclass


@dataclass
class RequestRecord:
    timestamp: float
    latency_ms: float
    tokens: int
    provider: str
    error: bool


class MetricsStore:
    def __init__(self, window_size: int = 200):
        self.records: deque = deque(maxlen=window_size)

    def record(self, latency_ms: float, tokens: int, provider: str, error: bool):
        self.records.append(
            RequestRecord(
                timestamp=time.time(),
                latency_ms=latency_ms,
                tokens=tokens,
                provider=provider,
                error=error,
            )
        )

    def summary(self) -> dict:
        if not self.records:
            return {
                "total_requests": 0,
                "error_rate": 0.0,
                "latency_p50": 0,
                "latency_p95": 0,
                "latency_avg": 0,
                "tokens_total": 0,
                "by_provider": {},
            }

        records = list(self.records)
        latencies = sorted(r.latency_ms for r in records)
        errors = [r for r in records if r.error]

        p50 = latencies[int(len(latencies) * 0.50)]
        p95 = latencies[min(int(len(latencies) * 0.95), len(latencies) - 1)]

        by_provider: dict = {}
        for r in records:
            if r.provider not in by_provider:
                by_provider[r.provider] = {"requests": 0, "errors": 0}
            by_provider[r.provider]["requests"] += 1
            if r.error:
                by_provider[r.provider]["errors"] += 1

        return {
            "total_requests": len(records),
            "error_rate": round(len(errors) / len(records) * 100, 2),
            "latency_p50": round(p50, 2),
            "latency_p95": round(p95, 2),
            "latency_avg": round(sum(latencies) / len(latencies), 2),
            "tokens_total": sum(r.tokens for r in records),
            "by_provider": by_provider,
        }


metrics_store = MetricsStore()
