"""Generates synthetic delivery orders.

Everything is fictional: invented cities, made-up volumes and rules. The
random seed is fixed, so every run produces exactly the same data, which
keeps the tests and the demo reproducible.

Run it with:  python -m app.seed
"""
import random
from datetime import datetime, timedelta

from app.db import connect, init_schema

# city -> (orders per day, how often it runs late). Eastvale is the problem city.
CITIES = {
    "Northport": (220, 0.10),
    "Eastvale": (180, 0.22),
    "Riverton": (150, 0.12),
    "Lakeside": (120, 0.08),
    "Hillcrest": (90, 0.15),
}


def generate_orders(days: int = 30, start: datetime = datetime(2026, 11, 1), seed: int = 42):
    """Yields one tuple per order, ready to insert."""
    rng = random.Random(seed)
    for day in range(days):
        date = start + timedelta(days=day)
        weekend = date.weekday() >= 5
        for city, (per_day, late_share) in CITIES.items():
            volume = int(per_day * (1.25 if weekend else 1.0) * rng.uniform(0.9, 1.1))
            for _ in range(volume):
                created = date + timedelta(minutes=rng.randint(10 * 60, 23 * 60))
                promised = rng.choice([25, 30, 35, 40])
                is_late = rng.random() < late_share
                delivered = promised + rng.randint(1, 25) if is_late else promised - rng.randint(0, 12)
                weight = round(rng.uniform(0.5, 14.0), 1)
                # Heavy orders sometimes need a second courier.
                couriers = 2 if weight > 10 and rng.random() < 0.5 else 1
                yield (city, created.isoformat(timespec="minutes"), promised, delivered, couriers, weight)


def seed(days: int = 30) -> int:
    """Rebuilds the orders table and returns how many rows were written."""
    conn = connect()
    init_schema(conn)
    conn.execute("DELETE FROM orders")
    rows = list(generate_orders(days))
    conn.executemany(
        "INSERT INTO orders (city, created_at, promised_minutes, delivered_minutes, courier_count, weight_kg)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()
    return len(rows)


if __name__ == "__main__":
    print(f"Seeded {seed()} orders.")
