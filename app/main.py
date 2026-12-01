"""Ops Copilot API.

Start it with:  uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs for the interactive API docs.
"""
from fastapi import FastAPI

from app.kpis import router as kpi_router

app = FastAPI(
    title="Ops Copilot",
    description="Delivery operations analytics on synthetic data.",
    version="0.1.0",
)
app.include_router(kpi_router)


@app.get("/health")
def health():
    return {"status": "ok"}
