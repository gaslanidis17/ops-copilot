def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_kpis_returns_one_row_per_city_per_day(client):
    rows = client.get("/kpis", params={"start": "2026-11-01", "end": "2026-11-03"}).json()
    assert len(rows) == 5 * 3  # 5 cities x 3 days
    assert {row["city"] for row in rows} == {"Northport", "Eastvale", "Riverton", "Lakeside", "Hillcrest"}


def test_city_filter(client):
    rows = client.get("/kpis", params={"start": "2026-11-01", "end": "2026-11-07", "city": "Eastvale"}).json()
    assert len(rows) == 7
    assert all(row["city"] == "Eastvale" for row in rows)


def test_rates_are_between_zero_and_one(client):
    for row in client.get("/kpis", params={"start": "2026-11-01", "end": "2026-11-07"}).json():
        assert 0 <= row["late_rate"] <= 1
        assert 0 <= row["second_courier_rate"] <= 1


def test_eastvale_runs_later_than_lakeside(client):
    # The seed makes Eastvale the problem city; the KPI should show it.
    rows = client.get("/kpis", params={"start": "2026-11-01", "end": "2026-11-07"}).json()
    def avg_late(city):
        rates = [r["late_rate"] for r in rows if r["city"] == city]
        return sum(rates) / len(rates)
    assert avg_late("Eastvale") > avg_late("Lakeside")


def test_rejects_reversed_dates(client):
    response = client.get("/kpis", params={"start": "2026-11-05", "end": "2026-11-01"})
    assert response.status_code == 400


def test_rejects_bad_date_format(client):
    response = client.get("/kpis", params={"start": "yesterday", "end": "2026-11-01"})
    assert response.status_code == 422  # FastAPI validates the date type for us
