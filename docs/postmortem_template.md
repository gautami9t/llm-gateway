# Incident Postmortem — INC-001

**Date:** 2025-04-13  
**Severity:** P2  
**Duration:** 18 minutes (10:22 UTC – 10:40 UTC)  
**Author:** Gautami Thakur  
**Status:** Resolved

---

## Summary

The LLM Gateway experienced elevated p95 latency (4,200ms vs 3,000ms threshold) on the `llama` provider for 18 minutes. Approximately 23% of requests during the window were affected. The alerting system detected the breach within 30 seconds and fired a Slack alert. No data loss occurred.

---

## Timeline

| Time (UTC) | Event |
|------------|-------|
| 10:22:00 | p95 latency begins climbing above 3,000ms threshold |
| 10:22:30 | Alert fired — INC-001 created, Slack notification sent |
| 10:24:00 | On-call engineer acknowledges alert |
| 10:26:00 | Investigation begins — Ollama process CPU usage at 98% |
| 10:31:00 | Root cause identified: concurrent request spike with no queue limit |
| 10:35:00 | Concurrency limit applied to Ollama requests |
| 10:40:00 | p95 latency returns below threshold — incident resolved |

---

## Root Cause

A burst of 40 simultaneous `/chat` requests was sent to the gateway (load test artifact). Ollama, running on a single GPU, queued all requests sequentially, causing each to wait while others completed. With an average response time of ~2s per request, requests at the back of the queue experienced latency of 10s+.

The gateway had no concurrency limiting or backpressure mechanism, so all requests were accepted and forwarded to Ollama simultaneously.

---

## Impact

- **Affected requests:** ~23% of requests in the 18-minute window
- **User-facing impact:** Slow or timed-out responses for interactive users
- **Data impact:** None — no requests were dropped, only delayed

---

## Resolution

Applied a semaphore-based concurrency limit (max 5 concurrent Ollama requests) in the gateway router. Requests beyond the limit now receive a 429 Too Many Requests response with a Retry-After header, allowing clients to back off gracefully.

---

## Action Items

| Action | Owner | Due |
|--------|-------|-----|
| Add concurrency limiter to router.py | Gautami | 2025-04-14 |
| Add `/metrics` field for queue depth | Gautami | 2025-04-15 |
| Set up load test suite to catch this in CI | Gautami | 2025-04-18 |
| Document Ollama capacity limits in runbook | Gautami | 2025-04-16 |

---

## What Went Well

- Alerting fired within 30 seconds of threshold breach
- Incident log captured structured data (metric, value, threshold, timestamp) automatically
- Fallback routing to `mistral` provider was available but not needed

## What Could Be Improved

- No runbook existed for this failure mode — engineer had to investigate from scratch
- No concurrency limiting meant the gateway accepted more load than it could serve
- Load testing was not part of the pre-deployment checklist
