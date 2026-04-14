import asyncio
import random

from fastapi import HTTPException

chaos_config: dict = {
    "enabled": False,
    "latency_ms": 2000,
    "error_rate": 0.3,
}


async def apply_chaos():
    if not chaos_config["enabled"]:
        return

    if chaos_config["latency_ms"] > 0:
        await asyncio.sleep(chaos_config["latency_ms"] / 1000)

    if random.random() < chaos_config["error_rate"]:
        raise HTTPException(status_code=503, detail="Chaos: simulated service failure")
