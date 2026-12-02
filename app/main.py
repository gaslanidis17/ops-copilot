"""Ops Copilot API.

Start it with:  uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs for the interactive API docs.

In the Docker image the same app also serves the built dashboard at /, so one
container is the whole demo.
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.ask import router as ask_router
from app.heatmap import router as heatmap_router
from app.kpis import router as kpi_router
from app.late_orders import router as late_orders_router
from app.playbook import router as playbook_router
from app.db import connect, init_schema
from app.seed import seed

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Hosts like Render start each container with an empty disk, so build the
    # database on startup if it isn't there. The seed is fixed, so the data is
    # the same every time.
    conn = connect()
    try:
        init_schema(conn)
        empty = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
    finally:
        conn.close()
    if empty:
        seed()
    yield


app = FastAPI(
    title="Ops Copilot",
    description="Delivery operations analytics on synthetic data.",
    version="0.6.0",
    lifespan=lifespan,
)
app.include_router(kpi_router)
app.include_router(late_orders_router)
app.include_router(ask_router)
app.include_router(heatmap_router)
app.include_router(playbook_router)


@app.get("/health")
def health():
    return {"status": "ok"}


# Registered last, so the API routes above take priority over the files.
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="dashboard")
