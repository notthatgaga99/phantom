# Phantom

False-positive reduction for security alerts, with a human still on the hook.

Phantom trains an **XGBoost** classifier, explains each score with **SHAP**, and can turn those values into plain language with a local **Ollama** model. The triage rule is the part that matters in an AI SOC: a confident false-positive score may become a **suppress candidate** only for low-severity alerts that are not on the CISA known-exploited list. Critical, high, and KEV alerts stay with an analyst. Nothing is auto-closed.

## Layout

- `phantom/api` — FastAPI (`/train`, `/predict`, `/explain`, `/health`)
- `phantom/ml` — XGBoost, SHAP, and `triage_alert`
- `phantom/db` — SQLAlchemy models
- `phantom/rag` — alert and code context
- `phantom/ui` — Streamlit dashboard
- `shared/` — config and the Ollama client

```python
from phantom.ml.triage import triage_alert

triage_alert(0.96, severity="low", kev=False)   # suppress_candidate, still not auto-closed
triage_alert(0.96, severity="critical", kev=False)  # investigate
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Run Ollama locally (`llama3.1:8b` by default). PostgreSQL and Milvus are optional.

```bash
python -m unittest phantom.tests.test_triage -v
uvicorn phantom.api.main:app --reload --port 8001
streamlit run phantom/ui/app.py
```

Companion project: [exude2.0](https://github.com/notthatgaga99/exude2.0).
