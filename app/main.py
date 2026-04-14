import asyncio
import time
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

load_dotenv()

from app.chaos.injector import apply_chaos, chaos_config
from app.monitoring.alerting import check_and_alert, get_incidents
from app.monitoring.metrics import metrics_store
from app.providers.router import route_request
from app.rag.retriever import retrieve_context

app = FastAPI(title="LLM Gateway", version="1.0.0")


class ChatRequest(BaseModel):
    prompt: str
    provider: str = "llama"  # "llama" or "mistral"
    model: str = "llama3.2"
    use_rag: bool = False


class ChatResponse(BaseModel):
    response: str
    provider: str
    model: str
    latency_ms: float
    tokens_used: Optional[int] = None


@app.on_event("startup")
async def startup_event():
    asyncio.create_task(alerting_loop())


async def alerting_loop():
    while True:
        await check_and_alert()
        await asyncio.sleep(30)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    start = time.time()

    prompt = req.prompt
    if req.use_rag:
        docs = retrieve_context(req.prompt)
        context = "\n".join([d.page_content for d in docs])
        if context:
            prompt = f"Context:\n{context}\n\nQuestion: {req.prompt}"

    try:
        await apply_chaos()
        response, tokens = await route_request(prompt, req.provider, req.model)
        latency_ms = (time.time() - start) * 1000
        metrics_store.record(latency_ms, tokens, req.provider, error=False)
        return ChatResponse(
            response=response,
            provider=req.provider,
            model=req.model,
            latency_ms=round(latency_ms, 2),
            tokens_used=tokens,
        )
    except Exception as e:
        latency_ms = (time.time() - start) * 1000
        metrics_store.record(latency_ms, 0, req.provider, error=True)
        raise HTTPException(status_code=503, detail=str(e))


@app.get("/metrics")
async def get_metrics():
    return metrics_store.summary()


@app.get("/incidents")
async def list_incidents():
    return get_incidents()


@app.post("/chaos/enable")
async def enable_chaos(latency_ms: int = 2000, error_rate: float = 0.3):
    chaos_config["enabled"] = True
    chaos_config["latency_ms"] = latency_ms
    chaos_config["error_rate"] = error_rate
    return {"chaos": "enabled", "latency_ms": latency_ms, "error_rate": error_rate}


@app.post("/chaos/disable")
async def disable_chaos():
    chaos_config["enabled"] = False
    return {"chaos": "disabled"}
