"""GET /kpis: daily delivery KPIs per city."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.db import connect

router = APIRouter()


class DailyKpi(BaseModel):
    city: str
    day: date
    orders: int
    avg_delivery_minutes: float
    late_rate: float              # share of orders delivered after the promised time
    second_courier_rate: float    # share of orders that needed two couriers


# One query does the whole aggregation in the database instead of in Python.
# AVG over a 0/1 expression gives a rate directly.
KPI_SQL = """
SELECT
    city,
    substr(created_at, 1, 10)                                AS day,
    COUNT(*)                                                 AS orders,
    ROUND(AVG(delivered_minutes), 1)                         AS avg_delivery_minutes,
    ROUND(AVG(CASE WHEN delivered_minutes > promised_minutes THEN 1.0 ELSE 0 END), 3) AS late_rate,
    ROUND(AVG(CASE WHEN courier_count > 1 THEN 1.0 ELSE 0 END), 3)                    AS second_courier_rate
FROM orders
WHERE substr(created_at, 1, 10) BETWEEN :start AND :end
  AND (:city IS NULL OR city = :city)
GROUP BY city, day
ORDER BY day, city
"""


@router.get("/kpis", response_model=list[DailyKpi])
def get_kpis(
    start: date = Query(..., description="First day, inclusive (YYYY-MM-DD)"),
    end: date = Query(..., description="Last day, inclusive (YYYY-MM-DD)"),
    city: Optional[str] = Query(None, description="Limit to one city"),
):
    if end < start:
        raise HTTPException(status_code=400, detail="end must be on or after start")
    if (end - start).days > 92:
        raise HTTPException(status_code=400, detail="date range is limited to 92 days")

    conn = connect()
    try:
        # Named parameters, never string formatting: the values can't inject SQL.
        rows = conn.execute(KPI_SQL, {"start": start.isoformat(), "end": end.isoformat(), "city": city}).fetchall()
    finally:
        conn.close()
    return [DailyKpi(**dict(row)) for row in rows]
