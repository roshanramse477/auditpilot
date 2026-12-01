"""TF-IDF retrieval of written policy clauses from data/policy.md."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

_CLAUSE_RE = re.compile(r"^(\d+)\.\s+\*\*(.+?)\*\*\s*:?\s*(.*)$")
_TABLE_SEPARATOR_RE = re.compile(r"^\|[\s\-|]+\|$")
_SUFFIXES = ("ations", "ation", "ings", "ing", "ed", "es", "s", "e")


def _stem(word: str) -> str:
    """Very light stemmer so 'approve', 'approved' and 'posting', 'posted' match."""
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            stem = word[: -len(suffix)]
            if suffix in ("ing", "ed") and len(stem) >= 2 and stem[-1] == stem[-2] and stem[-1] not in "lsz":
                stem = stem[:-1]
            return stem
    return word


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z]+", text.lower())
    return [_stem(w) for w in words if len(w) > 1 and w not in ENGLISH_STOP_WORDS]


def _clean(text: str) -> str:
    text = text.replace("*", "").replace("`", "").replace("|", " ")
    return re.sub(r"\s+", " ", text).strip()


def _parse_clauses(markdown: str) -> list[dict[str, str]]:
    """Split policy markdown into numbered clauses (table rows stay with their clause)."""
    raw_clauses: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw in markdown.splitlines():
        line = raw.strip()
        match = _CLAUSE_RE.match(line)
        if match:
            current = {"num": int(match.group(1)), "title": match.group(2).strip(), "lines": [match.group(3).strip()]}
            raw_clauses.append(current)
        elif current is not None and line and not _TABLE_SEPARATOR_RE.match(line):
            current["lines"].append(line)
    return [
        {
            "clause_id": f"POL-{c['num']}",
            "title": _clean(c["title"]),
            "text": _clean(" ".join(c["lines"])),
            "quote": _clean(c["lines"][0])[:240],
        }
        for c in raw_clauses
    ]


@lru_cache(maxsize=4)
def _load_index(path_str: str):
    clauses = _parse_clauses(Path(path_str).read_text(encoding="utf-8"))
    docs = [f"{c['title']} {c['title']} {c['text']}" for c in clauses]
    vectorizer = TfidfVectorizer(tokenizer=_tokenize, token_pattern=None, lowercase=False, sublinear_tf=True)
    matrix = vectorizer.fit_transform(docs)
    return clauses, vectorizer, matrix


def retrieve_policy(query: str, k: int = 3, data_dir: str = "data") -> dict[str, Any]:
    """Retrieve the written policy clauses most relevant to a question.

    Searches data/policy.md (split into clauses POL-1, POL-2, ...) with TF-IDF.
    Returns the top-k clauses, each with clause_id, title, a short quote and a
    relevance score. Use the returned clause_id and quote to cite policy in a
    finding. If no clause is returned, there is no policy support: do not raise
    a policy finding.

    Args:
        query: Short description of the control or rule, e.g. "self approval".
        k: Number of clauses to return (1 to 10, default 3).
        data_dir: Directory containing policy.md (default: "data").

    Returns:
        JSON-serialisable dict with keys test, flagged_ids (always empty),
        stats, notes and results (list of clauses).
    """
    path = Path(data_dir) / "policy.md"
    if not path.exists():
        return {"test": "retrieve_policy", "status": "FAILED", "flagged_ids": [], "stats": {}, "notes": [f"FAILED: {path} not found"], "results": []}
    if not query or not query.strip():
        return {"test": "retrieve_policy", "status": "FAILED", "flagged_ids": [], "stats": {}, "notes": ["FAILED: empty query"], "results": []}

    k = max(1, min(int(k), 10))
    clauses, vectorizer, matrix = _load_index(str(path.resolve()))
    scores = linear_kernel(vectorizer.transform([query]), matrix).ravel()
    order = scores.argsort()[::-1][:k]
    results = [
        {
            "clause_id": clauses[i]["clause_id"],
            "title": clauses[i]["title"],
            "quote": clauses[i]["quote"],
            "score": round(float(scores[i]), 4),
        }
        for i in order
        if scores[i] > 0
    ]
    return {
        "test": "retrieve_policy",
        "flagged_ids": [],
        "stats": {"query": query, "k": k, "clauses_indexed": len(clauses), "returned": len(results)},
        "notes": ["Only cite clauses returned here; no clause returned means no policy finding."],
        "results": results,
    }
