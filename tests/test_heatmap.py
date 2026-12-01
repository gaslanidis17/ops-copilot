WEEK = {"start": "2026-11-01", "end": "2026-11-07"}  # the 7 seeded test days, one of each weekday


def test_one_cell_per_weekday_and_hour(client):
    cells = client.get("/heatmap", params={**WEEK, "city": "Eastvale"}).json()
    assert {c["weekday"] for c in cells} == set(range(7))
    assert {c["hour"] for c in cells} == set(range(10, 23))


def test_monday_is_zero(client):
    # 2026-11-02 is a Monday, so a one-day range must come back as weekday 0.
    cells = client.get("/heatmap", params={"city": "Eastvale", "start": "2026-11-02", "end": "2026-11-02"}).json()
    assert {c["weekday"] for c in cells} == {0}


def test_dinner_peak_is_hotter(client):
    cells = client.get("/heatmap", params={**WEEK, "city": "Eastvale"}).json()
    def avg(hours):
        rates = [c["late_rate"] for c in cells if c["hour"] in hours]
        return sum(rates) / len(rates)
    assert avg({19, 20, 21}) > avg({11, 12, 13}) * 1.5


def test_unknown_city_is_404(client):
    assert client.get("/heatmap", params={**WEEK, "city": "Atlantis"}).status_code == 404
