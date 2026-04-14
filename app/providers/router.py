from langsmith import traceable
from app.providers.ollama_llama import call_llama
from app.providers.ollama_mistral import call_mistral


@traceable(name="route-request", run_type="chain")
async def route_request(prompt: str, provider: str, model: str) -> tuple[str, int]:
    try:
        if provider == "llama":
            return await call_llama(prompt, model)
        elif provider == "mistral":
            return await call_mistral(prompt, model)
        else:
            raise ValueError(f"Unknown provider: {provider}")
    except Exception as e:
        # Fallback: if llama fails, retry with mistral (and vice versa)
        if provider == "llama":
            return await call_mistral(prompt, "mistral")
        elif provider == "mistral":
            return await call_llama(prompt, "llama3.2")
        raise
