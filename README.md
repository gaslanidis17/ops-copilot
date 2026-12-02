# Ops Copilot

[![CI](https://github.com/gaslanidis17/ops-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/gaslanidis17/ops-copilot/actions/workflows/ci.yml)

Delivery operations analytics with an AI layer, built step by step as a personal project. All data is synthetic: five invented cities and generated orders.

**[Live demo](https://ops-copilot-tdb2.onrender.com)** (free hosting, so the first load can take up to a minute while the server wakes up; the question box answers up to 20 questions a day).

![Dashboard: KPI cards with week-on-week change, city comparison, late-rate trend, lateness breakdown by hour and a weekday-by-hour heatmap](docs/dashboard.png)

Asking a question: Claude pulls the numbers through the API, looks up what to do in the ops playbook, and lists both, so every figure and recommendation can be checked.

![The ask panel answering "What should we do about Eastvale's dinner peak?" with late-rate figures, the playbook sections used and the tool calls made](docs/ask.png)

## Status

Steps 1 to 8 of the build:

- [x] FastAPI app with a health check
- [x] SQLite database with synthetic orders (`python -m app.seed`)
- [x] `GET /kpis`: daily orders, average delivery time, late rate and second-courier rate per city
- [x] Tests for both endpoints
- [x] `GET /late-orders`: splits a city's orders by hour, weight or courier count and shows which buckets run late (late rate, lift, share of late orders)
- [x] React and TypeScript dashboard: KPI cards, late-rate trend per city, and a lift chart showing where late orders come from
- [x] `POST /ask`: questions in plain English, answered by Claude calling the API as tools, with a structured answer and the exact queries it used
- [x] `GET /heatmap`: late rate by weekday and hour for one city
- [x] Dashboard polish: last 7 days against the 7 before (change arrows on the cards), a city table with the worst values in red, the worst city highlighted on the trend, a weekday × hour heatmap, loading states
- [x] Ops playbook search (RAG): `/ask` looks up the playbook for "what should we do" questions and lists the sections it used. `GET /playbook/search?q=...` shows what retrieval returns
- [x] CI: GitHub Actions runs the tests and a type-checked frontend build on every push
- [x] Docker: one image serves the API and the built dashboard; the database is generated on startup. CI builds the image on every push

## Run it

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
pytest
```

For `/ask`, put your Anthropic key in a `.env` file in the project root (git ignores it):

```
ANTHROPIC_API_KEY=sk-ant-...
```

Then start the API:

```bash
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

## Run it with Docker

```bash
docker build -t ops-copilot .
docker run -p 8000:8000 --env-file .env ops-copilot
```

Then open http://localhost:8000. Without a `.env` the dashboard works and only `/ask` is disabled.
Set `OPS_ASK_DAILY_LIMIT` (for example `25`) to cap how many questions a public deployment answers per day.

## How it's built

- **Tool calling, not text-to-SQL.** `/ask` gives Claude four tools: the two analytics endpoints, `search_playbook` and `give_answer`. The model never sees the database; it can only call the same code the API runs, so every number in an answer comes from a real query, and the UI lists the calls it made.
- **Retrieval over a playbook (RAG).** `playbook/` holds six short Markdown files of invented operating rules. Each `##` section is one passage, ranked with BM25 keyword scoring written in about 40 lines (`app/playbook.py`). For "what should we do" questions the model searches it and must list the sections it used, so advice comes from the documents, not the model's general knowledge. BM25 needs no extra API and gives the same result every time; it doesn't know synonyms ("losing" vs "leaving"), which is where embeddings would come in at a larger scale.
- **Structured output through a tool schema.** The final answer arrives as the `give_answer` tool call, so it always matches the response model (answer plus key numbers) instead of free text to parse.
- **Guard rails.** A step limit stops a confused model from looping, and tool errors (for example a misspelt city) are sent back so the model can correct itself.
- **Tested without the API.** The `/ask` tests replay scripted responses from a fake client, so they cost nothing and give the same result every run.

- **Frontend types mirror the API.** `frontend/src/types.ts` matches the Pydantic models, so the TypeScript compiler catches a field the backend doesn't send.

- **SQL does the aggregation.** `GET /kpis` is one `GROUP BY` query; Python only validates input and shapes the response.
- **Parameterised queries only.** Values are passed as named parameters, never formatted into the SQL string.
- **A whitelist where SQL is built dynamically.** The `by` parameter picks a bucket expression from a fixed dictionary; user text never reaches the SQL.
- **Reproducible data.** The seed uses a fixed random seed, so tests and demos always see the same numbers. Lateness has built-in causes: every city slows down at the dinner peak (19:00 to 22:00), Eastvale much more than the others, and heavy orders run late more often.
