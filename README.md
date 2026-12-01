# Ops Copilot

Delivery operations analytics with an AI layer, built step by step as a personal project. All data is synthetic: five invented cities and generated orders.

## Status

Step 1 of the build:

- [x] FastAPI app with a health check
- [x] SQLite database with synthetic orders (`python -m app.seed`)
- [x] `GET /kpis`: daily orders, average delivery time, late rate and second-courier rate per city
- [x] Tests for the KPI endpoint
- [ ] Late-order analysis
- [ ] `/ask`: questions answered by an LLM that calls the API as tools
- [ ] Retrieval over a small ops playbook (RAG)
- [ ] Docker and CI
- [ ] Frontend

## Run it

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
pytest
uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000/docs>.

## How it's built

- **SQL does the aggregation.** `GET /kpis` is one `GROUP BY` query; Python only validates input and shapes the response.
- **Parameterised queries only.** Values are passed as named parameters, never formatted into the SQL string.
- **Reproducible data.** The seed uses a fixed random seed, so tests and demos always see the same numbers. Eastvale is deliberately the city that runs late.
