# Ops Copilot

Delivery operations analytics with an AI layer, built step by step as a personal project. All data is synthetic: five invented cities and generated orders.

## Status

Steps 1 to 3 of the build:

- [x] FastAPI app with a health check
- [x] SQLite database with synthetic orders (`python -m app.seed`)
- [x] `GET /kpis`: daily orders, average delivery time, late rate and second-courier rate per city
- [x] Tests for both endpoints
- [x] `GET /late-orders`: splits a city's orders by hour, weight or courier count and shows which buckets run late (late rate, lift, share of late orders)
- [x] React and TypeScript dashboard: KPI cards, late-rate trend per city, and a lift chart showing where late orders come from
- [ ] `/ask`: questions answered by an LLM that calls the API as tools
- [ ] Retrieval over a small ops playbook (RAG)
- [ ] Docker and CI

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

In a second terminal, start the dashboard:

```bash
cd frontend
npm install
npm run dev
```

Then open <http://localhost:5173>. Vite forwards the API calls to port 8000, so both run side by side with no CORS setup.

## How it's built

- **Frontend types mirror the API.** `frontend/src/types.ts` matches the Pydantic models, so the TypeScript compiler catches a field the backend doesn't send.

- **SQL does the aggregation.** `GET /kpis` is one `GROUP BY` query; Python only validates input and shapes the response.
- **Parameterised queries only.** Values are passed as named parameters, never formatted into the SQL string.
- **A whitelist where SQL is built dynamically.** The `by` parameter picks a bucket expression from a fixed dictionary; user text never reaches the SQL.
- **Reproducible data.** The seed uses a fixed random seed, so tests and demos always see the same numbers. Lateness has built-in causes: every city slows down at the dinner peak (19:00 to 22:00), Eastvale much more than the others, and heavy orders run late more often.
