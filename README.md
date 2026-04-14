# LLM Gateway

A production-grade FastAPI service that proxies requests across multiple LLM providers (Llama 3.2 + Mistral via Ollama), instruments every call with Langsmith tracing, detects anomalies, fires structured Slack alerts, and serves a live Streamlit monitoring dashboard.

Built to demonstrate Support Engineer skills: multi-provider routing, observability, incident management, and on-call tooling.

---

## Architecture

```
Client → FastAPI Gateway → Provider Router → Ollama (Llama 3.2 / Mistral)
                       ↓                          ↓
                  RAG (ChromaDB)           Langsmith Tracing
                       ↓
              Metrics + Alerting → Slack Webhook
                       ↓
              Streamlit Dashboard
```

---

## Stack

| Component | Technology |
|-----------|-----------|
| API Gateway | FastAPI + Uvicorn |
| LLM Providers | Ollama (Llama 3.2, Mistral) |
| RAG | ChromaDB + sentence-transformers |
| Tracing | Langsmith |
| Alerting | Slack Incoming Webhooks |
| Dashboard | Streamlit + Plotly |
| Containers | Docker + docker-compose |

---

## Quick Start

### Prerequisites
- [Ollama](https://ollama.ai) installed and running
- Python 3.11+

### 1. Pull models
```bash
ollama pull llama3.2
ollama pull mistral
```

### 2. Install dependencies
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment
Copy `.env.example` to `.env` and fill in your keys:
```bash
cp .env.example .env
```

### 4. Ingest documents (RAG)
```bash
python -m app.rag.ingest
```

### 5. Start the gateway
```bash
uvicorn app.main:app --reload
```

### 6. Start the dashboard (separate terminal)
```bash
streamlit run dashboard/app.py
```

---

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/chat` | POST | Send a prompt to an LLM provider |
| `/metrics` | GET | Live metrics (latency, error rate, tokens) |
| `/incidents` | GET | Structured incident log |
| `/chaos/enable` | POST | Inject latency + errors |
| `/chaos/disable` | POST | Disable chaos |

### Example request
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is a hedge fund?", "provider": "llama", "use_rag": true}'
```

---

## Monitoring

The gateway tracks rolling metrics across the last 200 requests:
- **p95 latency** — alert fires if > 3,000ms
- **Error rate** — alert fires if > 5%
- **Token usage** — tracked per request

Alerts are fired to Slack and logged to `incidents.json` as structured JSON.

---

## Chaos Engineering

Use the chaos endpoints to simulate production failures and verify the alerting system responds:

```bash
# Enable chaos: 2s latency + 30% error rate
curl -X POST "http://localhost:8000/chaos/enable?latency_ms=2000&error_rate=0.3"

# Send some requests — watch Slack and the incidents log
curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"prompt": "test", "provider": "llama"}'

# Disable chaos
curl -X POST http://localhost:8000/chaos/disable
```

---

## Incident Management

See [docs/postmortem_template.md](docs/postmortem_template.md) for a worked example postmortem using a real incident triggered by the chaos endpoint.

Incidents are stored in `incidents.json`:
```json
{
  "incident_id": "INC-001",
  "triggered_at": "2025-04-13T10:22:00Z",
  "metric": "latency_p95_ms",
  "value": 4200,
  "threshold": 3000,
  "status": "open"
}
```
