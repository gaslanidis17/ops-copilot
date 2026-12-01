"""GET /heatmap: late rate for one city by weekday and hour."""
from datetime import date

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.db import connect

router = APIRouter()


class HeatCell(BaseModel):
    weekday: int   # 0 = Monday ... 6 = Sunday
    hour: int
    orders: int
    late_rate: float


# SQLite's %w counts Sunday as 0; (%w + 6) % 7 shifts it so Monday is 0.
HEATMAP_SQL = """
SELECT
    (CAST(strftime('%w', created_at) AS INTEGER) + 6) % 7          AS weekday,
    CAST(substr(created_at, 12, 2) AS INTEGER)                      AS hour,
    COUNT(*)                                                        AS orders,
    ROUND(AVG(CASE WHEN delivered_minutes > promised_minutes THEN 1.0 ELSE 0 END), 3) AS late_rate
FROM orders
WHERE city = :city AND substr(created_at, 1, 10) BETWEEN :start AND :end
GROUP BY weekday, hour
ORDER BY weekday, hour
"""


@router.get("/heatmap", response_model=list[HeatCell])
def heatmap(
    city: str = Query(...),
    start: date = Query(...),
    end: date = Query(...),
):
    if end < start:
        raise HTTPException(status_code=400, detail="end must be on or after start")
    conn = connect()
    try:
        rows = conn.execute(HEATMAP_SQL, {"city": city, "start": start.isoformat(), "end": end.isoformat()}).fetchall()
    finally:
        conn.close()
    if not rows:
        raise HTTPException(status_code=404, detail=f"no orders for {city} in that period")
    return [HeatCell(**dict(r)) for r in rows]
