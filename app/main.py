"""Ops Copilot API.

Start it with:  uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs for the interactive API docs.
"""
from fastapi import FastAPI

from app.ask import router as ask_router
from app.heatmap import router as heatmap_router
from app.kpis import router as kpi_router
from app.late_orders import router as late_orders_router
from app.playbook import router as playbook_router

app = FastAPI(
    title="Ops Copilot",
    description="Delivery operations analytics on synthetic data.",
    version="0.5.0",
)
app.include_router(kpi_router)
app.include_router(late_orders_router)
app.include_router(ask_router)
app.include_router(heatmap_router)
app.include_router(playbook_router)


@app.get("/health")
def health():
    return {"status": "ok"}
