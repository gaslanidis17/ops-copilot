import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A test client backed by a fresh, seeded database in a temp folder."""
    monkeypatch.setenv("OPS_DB_PATH", str(tmp_path / "test.db"))
    from app.seed import seed
    seed(days=7)
    from app.main import app
    return TestClient(app)
