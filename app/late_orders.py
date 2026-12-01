"""GET /late-orders: where a city's late orders come from.

Splits one city's orders into buckets (by hour, by order weight or by
courier count) and shows, for each bucket, how late it runs compared with
the city as a whole. A lift above 1 means the bucket is worse than average.
"""
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.db import connect

router = APIRouter()

# The bucket column is the one piece of SQL we build from user input, so it
# comes from this fixed list only. The user picks a key; they never send SQL.
BUCKET_SQL = {
    "hour": "printf('%02d:00', CAST(substr(created_at, 12, 2) AS INTEGER))",
    "weight": """CASE
                    WHEN weight_kg < 3  THEN '1 light (<3 kg)'
                    WHEN weight_kg <= 10 THEN '2 medium (3-10 kg)'
                    ELSE '3 heavy (>10 kg)'
                 END""",
    "couriers": "CASE WHEN courier_count > 1 THEN 'two couriers' ELSE 'one courier' END",
}

LATE = "delivered_minutes > promised_minutes"


class Bucket(BaseModel):
    bucket: str
    orders: int
    late_orders: int
    late_rate: float
    lift: float               # bucket late rate / city late rate
    share_of_late: float      # share of all the city's late orders that fall in this bucket
    avg_minutes_late: float   # among the late orders only


class LateOrdersReport(BaseModel):
    city: str
    start: date
    end: date
    by: str
    orders: int
    late_orders: int
    late_rate: float
    buckets: list[Bucket]


@router.get("/late-orders", response_model=LateOrdersReport)
def late_orders(
    city: str = Query(..., description="City to analyse"),
    start: date = Query(..., description="First day, inclusive (YYYY-MM-DD)"),
    end: date = Query(..., description="Last day, inclusive (YYYY-MM-DD)"),
    by: Literal["hour", "weight", "couriers"] = Query("hour", description="How to split the orders"),
):
    if end < start:
        raise HTTPException(status_code=400, detail="end must be on or after start")

    params = {"city": city, "start": start.isoformat(), "end": end.isoformat()}
    where = "city = :city AND substr(created_at, 1, 10) BETWEEN :start AND :end"

    conn = connect()
    try:
        total = conn.execute(
            f"SELECT COUNT(*) AS orders, SUM(CASE WHEN {LATE} THEN 1 ELSE 0 END) AS late FROM orders WHERE {where}",
            params,
        ).fetchone()
        if total["orders"] == 0:
            raise HTTPException(status_code=404, detail=f"no orders for {city} in that period")

        rows = conn.execute(
            f"""
            SELECT
                {BUCKET_SQL[by]}                                  AS bucket,
                COUNT(*)                                          AS orders,
                SUM(CASE WHEN {LATE} THEN 1 ELSE 0 END)           AS late_orders,
                AVG(CASE WHEN {LATE} THEN delivered_minutes - promised_minutes END) AS avg_minutes_late
            FROM orders
            WHERE {where}
            GROUP BY bucket
            ORDER BY bucket
            """,
            params,
        ).fetchall()
    finally:
        conn.close()

    city_late_rate = total["late"] / total["orders"]
    buckets = []
    for row in rows:
        rate = row["late_orders"] / row["orders"]
        buckets.append(Bucket(
            bucket=row["bucket"].lstrip("123 ") if by == "weight" else row["bucket"],
            orders=row["orders"],
            late_orders=row["late_orders"],
            late_rate=round(rate, 3),
            lift=round(rate / city_late_rate, 2) if city_late_rate else 0.0,
            share_of_late=round(row["late_orders"] / total["late"], 3) if total["late"] else 0.0,
            avg_minutes_late=round(row["avg_minutes_late"] or 0, 1),
        ))

    return LateOrdersReport(
        city=city, start=start, end=end, by=by,
        orders=total["orders"], late_orders=total["late"],
        late_rate=round(city_late_rate, 3), buckets=buckets,
    )
