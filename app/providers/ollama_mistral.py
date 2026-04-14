import os
from openai import AsyncOpenAI
from langsmith import traceable

client = AsyncOpenAI(
    base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434") + "/v1",
    api_key="ollama",
)


@traceable(name="ollama-mistral", run_type="llm")
async def call_mistral(prompt: str, model: str = "mistral") -> tuple[str, int]:
    response = await client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    content = response.choices[0].message.content or ""
    tokens = response.usage.total_tokens if response.usage else 0
    return content, tokens
