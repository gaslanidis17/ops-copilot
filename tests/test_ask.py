"""Tests for /ask with a scripted fake Claude, so they cost nothing and never change."""
from types import SimpleNamespace as NS

import pytest
from fastapi import HTTPException

from app.ask import AskRequest, ask


def tool_use(id, name, input):
    return NS(type="tool_use", id=id, name=name, input=input)


class FakeClient:
    """Plays back a fixed list of responses and records what it was sent."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.sent = []
        self.messages = self

    def create(self, **kwargs):
        # Copy the list: the endpoint keeps appending to it after this call.
        self.sent.append({**kwargs, "messages": list(kwargs["messages"])})
        return NS(content=self.responses.pop(0))


@pytest.fixture()
def db(client):
    # The shared `client` fixture seeds a temp database; we only need that side effect.
    return client


def test_runs_a_tool_and_returns_the_structured_answer(db):
    fake = FakeClient([
        [tool_use("t1", "get_late_orders", {"city": "Eastvale", "start": "2026-11-01", "end": "2026-11-07", "by": "hour"})],
        [tool_use("t2", "give_answer", {
            "answer": "Eastvale is late mostly at the dinner peak.",
            "key_numbers": [{"label": "20:00 lift", "value": "1.9"}],
        })],
    ])
    result = ask(AskRequest(question="Why is Eastvale late?"), client=fake)

    assert result.answer.startswith("Eastvale")
    assert result.key_numbers[0].value == "1.9"
    assert [c.name for c in result.tool_calls] == ["get_late_orders"]

    # The second request must carry the real tool result back to the model.
    tool_result = fake.sent[1]["messages"][-1]["content"][0]
    assert tool_result["tool_use_id"] == "t1" and tool_result["is_error"] is False
    assert '"city": "Eastvale"' in tool_result["content"]


def test_tool_errors_go_back_to_the_model(db):
    fake = FakeClient([
        [tool_use("t1", "get_late_orders", {"city": "Atlantis", "start": "2026-11-01", "end": "2026-11-07", "by": "hour"})],
        [tool_use("t2", "give_answer", {"answer": "No data for Atlantis.", "key_numbers": []})],
    ])
    ask(AskRequest(question="How is Atlantis doing?"), client=fake)
    tool_result = fake.sent[1]["messages"][-1]["content"][0]
    assert tool_result["is_error"] is True and "Atlantis" in tool_result["content"]


def test_stops_after_the_step_limit(db):
    loop = [[tool_use(f"t{i}", "get_kpis", {"start": "2026-11-01", "end": "2026-11-02"})] for i in range(10)]
    with pytest.raises(HTTPException) as error:
        ask(AskRequest(question="Keep going"), client=FakeClient(loop))
    assert error.value.status_code == 502


def test_plain_text_reply_is_returned_as_the_answer(db):
    fake = FakeClient([[NS(type="text", text="I can only answer questions about delivery data.")]])
    result = ask(AskRequest(question="What's the weather?"), client=fake)
    assert "delivery data" in result.answer and result.tool_calls == []


def test_missing_api_key_is_a_clear_503(db, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    response = db.post("/ask", json={"question": "Why is Eastvale late?"})
    assert response.status_code == 503
    assert "ANTHROPIC_API_KEY" in response.json()["detail"]


def test_playbook_search_feeds_the_answer_and_its_sources(db):
    fake = FakeClient([
        [tool_use("t1", "search_playbook", {"query": "dinner peak courier bonus"})],
        [tool_use("t2", "give_answer", {
            "answer": "Add a 19:00-21:00 courier bonus in Eastvale.",
            "key_numbers": [],
            "sources": ["dinner-peak > Actions"],
        })],
    ])
    result = ask(AskRequest(question="What should we do about Eastvale's dinner peak?"), client=fake)

    # The retrieved playbook text must reach the model, with its source label.
    tool_result = fake.sent[1]["messages"][-1]["content"][0]
    assert "dinner-peak > Actions" in tool_result["content"]
    assert "peak-hour courier bonus" in tool_result["content"]
    assert result.sources == ["dinner-peak > Actions"]


def test_empty_playbook_search_tells_the_model(db):
    fake = FakeClient([
        [tool_use("t1", "search_playbook", {"query": "quantum chromodynamics"})],
        [tool_use("t2", "give_answer", {"answer": "The playbook doesn't cover that.", "key_numbers": []})],
    ])
    result = ask(AskRequest(question="What is our quantum policy?"), client=fake)
    assert "nothing in the playbook matches" in fake.sent[1]["messages"][-1]["content"][0]["content"]
    assert result.sources == []


def test_daily_limit_blocks_after_the_cap(monkeypatch):
    import app.ask as ask_module
    monkeypatch.setattr(ask_module, "DAILY_LIMIT", 2)
    monkeypatch.setattr(ask_module, "_usage", {"day": None, "count": 0})
    ask_module.use_daily_quota()
    ask_module.use_daily_quota()
    with pytest.raises(HTTPException) as error:
        ask_module.use_daily_quota()
    assert error.value.status_code == 429


def test_no_limit_by_default(monkeypatch):
    import app.ask as ask_module
    monkeypatch.setattr(ask_module, "DAILY_LIMIT", 0)
    for _ in range(100):
        ask_module.use_daily_quota()
