"""Search over the ops playbook: the "retrieval" in RAG.

The playbook is a folder of Markdown files. Each "## " section is one passage,
so an answer can point at the exact rule it used.

Ranking is BM25, the classic keyword-search formula. A passage scores high when
it contains the query's words, especially rare words ("compensation") rather
than common ones ("order"), and short passages aren't beaten by long ones just
for containing more words. For a few dozen passages that's accurate enough, it
needs no extra API key, and the same query always gives the same result, which
keeps the tests simple. With thousands of documents I would switch to embeddings.
"""
import math
import os
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Query
from pydantic import BaseModel

router = APIRouter()

PLAYBOOK_DIR = Path(os.environ.get("OPS_PLAYBOOK_DIR", Path(__file__).parent.parent / "playbook"))

# Words too common to say anything about a passage.
STOPWORDS = set("""a an and are as at be by do does for from has have how i if in is it its more no not of on
or should than that the their them then there these they this to too was we what when where which who why
will with within without you your our""".split())

# BM25's two settings, at their usual values: k1 limits how much repeating a word
# helps, b sets how strongly long passages are penalised.
K1, B = 1.5, 0.75


class Passage(BaseModel):
    doc: str       # file name without .md, e.g. "dinner-peak"
    title: str     # the document's "# " heading
    section: str   # the passage's "## " heading
    text: str
    score: float = 0.0


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    # Crude plural folding so "couriers" matches "courier".
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in words if w not in STOPWORDS]


def split_sections(doc: str, markdown: str) -> list[Passage]:
    title = doc
    passages: list[Passage] = []
    for block in re.split(r"^## ", markdown, flags=re.MULTILINE):
        if block.startswith("# "):              # text before the first "## " holds the title
            title = block.splitlines()[0][2:].strip()
            continue
        heading, _, body = block.partition("\n")
        if body.strip():
            passages.append(Passage(doc=doc, title=title, section=heading.strip(), text=" ".join(body.split())))
    return passages


@lru_cache  # the files don't change while the server runs, so index them once
def load_index() -> tuple[list[Passage], list[Counter], dict[str, int], float]:
    passages = [p for path in sorted(PLAYBOOK_DIR.glob("*.md")) if path.stem != "README"
                for p in split_sections(path.stem, path.read_text(encoding="utf-8"))]
    # Heading words count too: "Second courier rule" should match a second-courier question.
    counts = [Counter(tokenize(f"{p.title} {p.section} {p.text}")) for p in passages]
    doc_freq = Counter(word for c in counts for word in c)   # how many passages contain each word
    avg_len = sum(sum(c.values()) for c in counts) / max(len(counts), 1)
    return passages, counts, doc_freq, avg_len


def search(query: str, k: int = 3) -> list[Passage]:
    passages, counts, doc_freq, avg_len = load_index()
    n = len(passages)
    results = []
    for passage, words in zip(passages, counts):
        length = sum(words.values())
        score = 0.0
        for term in set(tokenize(query)):
            if term not in words:
                continue
            # Rare words are worth more (IDF). The +1 keeps the value positive.
            idf = math.log(1 + (n - doc_freq[term] + 0.5) / (doc_freq[term] + 0.5))
            tf = words[term]
            score += idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * length / avg_len))
        if score > 0:
            results.append(passage.model_copy(update={"score": round(score, 3)}))
    return sorted(results, key=lambda p: p.score, reverse=True)[:k]


@router.get("/playbook/search", response_model=list[Passage])
def search_endpoint(q: str = Query(..., min_length=2), k: int = Query(3, ge=1, le=10)):
    return search(q, k)
