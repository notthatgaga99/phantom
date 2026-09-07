# Phantom

False-positive reduction for security alerts, with explainable AI.

Phantom trains an **XGBoost** classifier on labeled alerts, explains each decision with **SHAP**, and turns those values into plain language via a local **Ollama** LLM. A FastAPI service and Streamlit UI sit on top of PostgreSQL (alerts) and optional Milvus (RAG context).

## Layout

- `phantom/api` — FastAPI (`/train`, `/predict`, `/explain`, `/health`)
- `phantom/ml` — XGBoost training and SHAP explanations
- `phantom/db` — SQLAlchemy models
- `phantom/rag` — alert/code context retrieval
- `phantom/ui` — Streamlit dashboard
- `shared/` — config, Ollama LLM client, embeddings, Milvus

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Run Ollama locally (`llama3.1:8b` by default). Optional: PostgreSQL and Milvus.

```bash
uvicorn phantom.api.main:app --reload --port 8001
streamlit run phantom/ui/app.py
```

Companion project: [exude2.0](https://github.com/notthatgaga99/exude2.0).
