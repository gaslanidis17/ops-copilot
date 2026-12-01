WEEK = {"start": "2026-11-01", "end": "2026-11-07"}


def report(client, city, by):
    return client.get("/late-orders", params={**WEEK, "city": city, "by": by})


def test_hour_buckets_cover_opening_hours(client):
    body = report(client, "Eastvale", "hour").json()
    hours = [b["bucket"] for b in body["buckets"]]
    assert hours[0] == "10:00" and hours[-1] in ("22:00", "23:00")


def test_bucket_counts_add_up_to_the_city_total(client):
    body = report(client, "Northport", "weight").json()
    assert sum(b["orders"] for b in body["buckets"]) == body["orders"]
    assert sum(b["late_orders"] for b in body["buckets"]) == body["late_orders"]
    assert abs(sum(b["share_of_late"] for b in body["buckets"]) - 1) < 0.01


def test_finds_eastvale_dinner_peak(client):
    buckets = {b["bucket"]: b for b in report(client, "Eastvale", "hour").json()["buckets"]}
    dinner = [buckets[h]["late_rate"] for h in ("19:00", "20:00", "21:00")]
    lunch = [buckets[h]["late_rate"] for h in ("12:00", "13:00", "14:00")]
    assert min(dinner) > max(lunch)
    assert all(buckets[h]["lift"] > 1.3 for h in ("19:00", "20:00", "21:00"))


def test_heavy_orders_run_later(client):
    buckets = {b["bucket"]: b for b in report(client, "Riverton", "weight").json()["buckets"]}
    assert buckets["heavy (>10 kg)"]["late_rate"] > buckets["light (<3 kg)"]["late_rate"]


def test_courier_split(client):
    names = {b["bucket"] for b in report(client, "Northport", "couriers").json()["buckets"]}
    assert names == {"one courier", "two couriers"}


def test_unknown_city_is_404(client):
    assert report(client, "Atlantis", "hour").status_code == 404


def test_unknown_grouping_is_rejected(client):
    # Only hour, weight and couriers are allowed, so no user text reaches the SQL.
    assert report(client, "Eastvale", "city; DROP TABLE orders").status_code == 422
