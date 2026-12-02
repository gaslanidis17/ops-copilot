from fastapi.testclient import TestClient


def test_empty_database_is_seeded_on_startup(tmp_path, monkeypatch):
    # Like a fresh container on Render: no database file at all.
    monkeypatch.setenv("OPS_DB_PATH", str(tmp_path / "fresh.db"))
    from app.main import app
    with TestClient(app) as client:   # "with" runs the startup code
        rows = client.get("/kpis", params={"start": "2026-11-01", "end": "2026-11-01"}).json()
    assert {r["city"] for r in rows} == {"Northport", "Eastvale", "Riverton", "Lakeside", "Hillcrest"}
