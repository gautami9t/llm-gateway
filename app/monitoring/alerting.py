import json
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx

from app.monitoring.metrics import metrics_store

INCIDENTS_FILE = Path("incidents.json")

THRESHOLDS = {
    "latency_p95_ms": int(os.getenv("LATENCY_P95_THRESHOLD_MS", 3000)),
    "error_rate_pct": float(os.getenv("ERROR_RATE_THRESHOLD_PCT", 5.0)),
}

SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")

_incident_counter = {"count": 0}
_last_alerted: dict[str, float] = {}  # metric -> timestamp of last alert
COOLDOWN_SECONDS = 300  # don't re-alert the same metric within 5 minutes


def get_incidents() -> list:
    if not INCIDENTS_FILE.exists():
        return []
    with open(INCIDENTS_FILE) as f:
        return json.load(f)


def _save_incident(incident: dict):
    incidents = get_incidents()
    incidents.append(incident)
    with open(INCIDENTS_FILE, "w") as f:
        json.dump(incidents, f, indent=2)


async def _fire_slack_alert(metric: str, value: float, threshold: float):
    if not SLACK_WEBHOOK_URL:
        return
    message = {
        "text": (
            f":rotating_light: *LLM Gateway Alert*\n"
            f"Metric `{metric}` breached threshold\n"
            f"Current: `{value}` | Threshold: `{threshold}`\n"
            f"Time: {datetime.now(timezone.utc).isoformat()}"
        )
    }
    async with httpx.AsyncClient() as client:
        await client.post(SLACK_WEBHOOK_URL, json=message, timeout=5)


async def check_and_alert():
    summary = metrics_store.summary()
    if summary["total_requests"] == 0:
        return

    checks = {
        "latency_p95_ms": summary["latency_p95"],
        "error_rate_pct": summary["error_rate"],
    }

    now = datetime.now(timezone.utc).timestamp()
    for metric, value in checks.items():
        threshold = THRESHOLDS.get(metric, float("inf"))
        last = _last_alerted.get(metric, 0)
        if value > threshold and (now - last) > COOLDOWN_SECONDS:
            _incident_counter["count"] += 1
            incident = {
                "incident_id": f"INC-{_incident_counter['count']:03d}",
                "triggered_at": datetime.now(timezone.utc).isoformat(),
                "metric": metric,
                "value": value,
                "threshold": threshold,
                "status": "open",
            }
            _save_incident(incident)
            _last_alerted[metric] = now
            await _fire_slack_alert(metric, value, threshold)
