import time

import plotly.express as px
import requests
import streamlit as st

GATEWAY_URL = "http://localhost:8000"

st.set_page_config(page_title="LLM Gateway Monitor", layout="wide")
st.title("LLM Gateway — Live Monitor")

refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 5, 60, 10)


def fetch(path: str):
    try:
        return requests.get(f"{GATEWAY_URL}{path}", timeout=3).json()
    except Exception:
        return None


# --- Metrics ---
metrics = fetch("/metrics")

if metrics:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Requests", metrics["total_requests"])
    col2.metric(
        "p95 Latency (ms)",
        metrics["latency_p95"],
        delta=f"threshold 3000ms",
        delta_color="inverse" if metrics["latency_p95"] > 3000 else "off",
    )
    col3.metric(
        "Error Rate",
        f"{metrics['error_rate']}%",
        delta="threshold 5%",
        delta_color="inverse" if metrics["error_rate"] > 5 else "off",
    )
    col4.metric("Total Tokens", metrics["tokens_total"])

    st.divider()

    if metrics["by_provider"]:
        st.subheader("Requests by Provider")
        rows = [
            {"Provider": k, "Requests": v["requests"], "Errors": v["errors"]}
            for k, v in metrics["by_provider"].items()
        ]
        fig = px.bar(rows, x="Provider", y=["Requests", "Errors"], barmode="group")
        st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("Gateway not reachable at localhost:8000 — is it running?")

# --- Incidents ---
st.subheader("Incidents")
incidents = fetch("/incidents") or []
if incidents:
    st.dataframe(incidents, use_container_width=True)
else:
    st.info("No incidents logged yet.")

# --- Chat tester ---
st.divider()
st.subheader("Test a Request")
with st.form("chat_form"):
    prompt = st.text_input("Prompt", placeholder="What is a hedge fund?")
    provider = st.selectbox("Provider", ["llama", "mistral"])
    use_rag = st.checkbox("Use RAG")
    submitted = st.form_submit_button("Send")

if submitted and prompt:
    try:
        resp = requests.post(
            f"{GATEWAY_URL}/chat",
            json={"prompt": prompt, "provider": provider, "use_rag": use_rag},
            timeout=60,
        )
        data = resp.json()
        st.success(f"**Response** ({data.get('latency_ms')}ms | {data.get('tokens_used')} tokens)")
        st.write(data.get("response"))
    except Exception as e:
        st.error(f"Request failed: {e}")

# --- Chaos controls ---
st.sidebar.divider()
st.sidebar.subheader("Chaos Controls")
if st.sidebar.button("Enable Chaos (2s latency + 30% errors)"):
    requests.post(f"{GATEWAY_URL}/chaos/enable", params={"latency_ms": 2000, "error_rate": 0.3})
    st.sidebar.success("Chaos enabled")
if st.sidebar.button("Disable Chaos"):
    requests.post(f"{GATEWAY_URL}/chaos/disable")
    st.sidebar.success("Chaos disabled")

time.sleep(refresh_interval)
st.rerun()
