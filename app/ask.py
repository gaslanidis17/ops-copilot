"""POST /ask: questions about the data, answered by Claude using our API as tools.

How it works:
1. The question goes to Claude with four tools: get_kpis, get_late_orders,
   search_playbook and give_answer.
2. Claude asks for data with the first two. We run them (the same code as
   the HTTP endpoints, so the same SQL) and send the results back.
3. For "what should we do" questions it searches the ops playbook. That's
   the RAG part: we retrieve the matching rules and hand them to the model,
   so its advice comes from our documents and not from its general knowledge.
4. Claude finishes by calling give_answer. Its input schema is our response
   format, so the final answer always comes back as structured JSON, with
   the playbook sections it relied on listed as sources.

The model never sees the database or the files. It can only read what the
tools return, which is why every number and rule can be traced back.
"""
import json
import os
import threading
from datetime import date, datetime, timezone
from typing import Any

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.kpis import get_kpis
from app.late_orders import late_orders
from app.playbook import search as search_playbook

load_dotenv()  # reads ANTHROPIC_API_KEY from .env, which git ignores

router = APIRouter()

MODEL = os.environ.get("OPS_MODEL", "claude-haiku-5-5")
MAX_STEPS = 6  # tool round-trips before we give up, so a confused model can't loop forever

# A public demo spends my API credits, so it gets a daily cap (set on the host,
# e.g. OPS_ASK_DAILY_LIMIT=25). Unset or 0 means no limit, for local use.
# The count lives in memory, so it also resets when the server restarts.
DAILY_LIMIT = int(os.environ.get("OPS_ASK_DAILY_LIMIT", "0"))
_usage = {"day": None, "count": 0}
_usage_lock = threading.Lock()


def use_daily_quota() -> None:
    """Counts one question, or raises 429 when today's limit is used up."""
    if DAILY_LIMIT <= 0:
        return
    today = datetime.now(timezone.utc).date()
    with _usage_lock:
        if _usage["day"] != today:
            _usage.update(day=today, count=0)
        if _usage["count"] >= DAILY_LIMIT:
            raise HTTPException(status_code=429, detail="the demo's daily question limit is used up; try again tomorrow")
        _usage["count"] += 1

SYSTEM_PROMPT = """You are an operations analyst for a food delivery company.
You answer questions about delivery performance using only the tools provided.

Data available: synthetic orders from 2026-11-01 to 2026-11-30 for five cities:
Northport, Eastvale, Riverton, Lakeside, Hillcrest.

Definitions:
- late_rate: share of orders delivered after the promised time.
- lift: a bucket's late rate divided by the city's overall late rate. Above 1 means
  that bucket is worse than the city's normal.

Rules:
- Always get numbers from the tools. Never estimate or invent a figure.
- For questions about what to do, rules, thresholds or who owns something, call
  search_playbook and base the recommendation on what it returns. If the playbook
  has nothing relevant, say so instead of inventing a policy.
- Search results are only the best matches, not the whole playbook. If something is
  missing from them, search again with other words, or say you didn't find it.
  Never claim the playbook doesn't cover something.
- List every playbook section you relied on in give_answer's sources.
- If the question needs a date range and none is given, use the whole month.
- Keep the answer short: at most four sentences an operations manager can act on.
- Only fetch data you will use in the answer.
- Always finish by calling give_answer."""

TOOLS = [
    {
        "name": "get_kpis",
        "description": "Daily KPIs per city: orders, average delivery minutes, late rate and second-courier rate.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start": {"type": "string", "description": "First day, YYYY-MM-DD"},
                "end": {"type": "string", "description": "Last day, YYYY-MM-DD"},
                "city": {"type": "string", "description": "Optional: one city only"},
            },
            "required": ["start", "end"],
        },
    },
    {
        "name": "get_late_orders",
        "description": "Breaks one city's orders into buckets (by hour, weight or courier count) "
                       "with late rate, lift and share of late orders per bucket.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string"},
                "start": {"type": "string", "description": "YYYY-MM-DD"},
                "end": {"type": "string", "description": "YYYY-MM-DD"},
                "by": {"type": "string", "enum": ["hour", "weight", "couriers"]},
            },
            "required": ["city", "start", "end", "by"],
        },
    },
    {
        "name": "search_playbook",
        "description": "Keyword search over the company's ops playbook (rules, thresholds, actions, owners). "
                       "Returns the best-matching sections. Use specific words, e.g. 'dinner peak courier bonus'.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "give_answer",
        "description": "Return the final answer to the user. Call this exactly once, at the end.",
        "input_schema": {
            "type": "object",
            "properties": {
                "answer": {"type": "string", "description": "At most four sentences."},
                "key_numbers": {
                    "type": "array",
                    "description": "The two to four figures the answer relies most on, taken from tool results.",
                    "maxItems": 4,
                    "items": {
                        "type": "object",
                        "properties": {"label": {"type": "string"}, "value": {"type": "string"}},
                        "required": ["label", "value"],
                    },
                },
                "sources": {
                    "type": "array",
                    "description": "Playbook sections used, as 'doc > section', copied from search_playbook results.",
                    "items": {"type": "string"},
                },
            },
            "required": ["answer", "key_numbers"],
        },
    },
]


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


class KeyNumber(BaseModel):
    label: str
    value: str


class ToolCall(BaseModel):
    name: str
    input: dict[str, Any]


class AskResponse(BaseModel):
    question: str
    answer: str
    key_numbers: list[KeyNumber]
    tool_calls: list[ToolCall]  # shown in the UI, so the user can see where the numbers came from
    sources: list[str] = []     # playbook sections the advice is based on


def run_tool(name: str, args: dict[str, Any]) -> Any:
    """Runs one tool by calling the same functions the HTTP endpoints use."""
    if name == "search_playbook":
        # Five passages, not three: with three, a whole section ("Who owns it") could be cut off
        # and the model would wrongly report that the playbook doesn't cover it.
        hits = search_playbook(args["query"], k=5)
        if not hits:
            return {"results": [], "note": "nothing in the playbook matches; try other words"}
        return {"results": [{"source": f"{p.doc} > {p.section}", "text": p.text} for p in hits]}
    start, end = date.fromisoformat(args["start"]), date.fromisoformat(args["end"])
    if name == "get_kpis":
        return [row.model_dump(mode="json") for row in get_kpis(start=start, end=end, city=args.get("city"))]
    if name == "get_late_orders":
        return late_orders(city=args["city"], start=start, end=end, by=args["by"]).model_dump(mode="json")
    raise ValueError(f"unknown tool {name}")


def get_client():
    """Creates the Anthropic client. Tests replace this with a fake."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise HTTPException(status_code=503, detail="ANTHROPIC_API_KEY is not set (add it to .env locally, or to the host's environment variables)")
    from anthropic import Anthropic
    return Anthropic()


@router.post("/ask", response_model=AskResponse)
def ask_endpoint(request: AskRequest):
    client = get_client()   # 503 first if there's no key, so a missing key doesn't use up the quota
    use_daily_quota()
    return ask(request, client)


def ask(request: AskRequest, client: Any) -> AskResponse:
    """The tool-calling loop. Separate from the route so tests can pass a fake client."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": request.question}]
    calls: list[ToolCall] = []

    for _ in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL, max_tokens=1024, system=SYSTEM_PROMPT, tools=TOOLS, messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            if block.name == "give_answer":
                return AskResponse(
                    question=request.question,
                    answer=block.input["answer"],
                    key_numbers=[KeyNumber(**n) for n in block.input.get("key_numbers", [])],
                    tool_calls=calls,
                    sources=block.input.get("sources", []),
                )
            calls.append(ToolCall(name=block.name, input=block.input))
            try:
                result, is_error = run_tool(block.name, block.input), False
            except (HTTPException, ValueError, KeyError) as error:
                # Send the error back so the model can fix its call (e.g. a misspelt city).
                detail = error.detail if isinstance(error, HTTPException) else str(error)
                result, is_error = {"error": detail}, True
            tool_results.append({
                "type": "tool_result", "tool_use_id": block.id,
                "content": json.dumps(result), "is_error": is_error,
            })

        if not tool_results:
            # The model replied in plain text without calling give_answer.
            text = " ".join(b.text for b in response.content if b.type == "text").strip()
            return AskResponse(question=request.question, answer=text or "No answer.", key_numbers=[], tool_calls=calls)
        messages.append({"role": "user", "content": tool_results})

    raise HTTPException(status_code=502, detail="the model did not finish within the step limit")
