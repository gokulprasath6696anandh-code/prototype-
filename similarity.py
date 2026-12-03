"""Similar-complaint detection: blends word overlap with character-level similarity."""
from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Iterable

from .textutil import normalise, tokenize

SIMILAR_THRESHOLD = 0.35
SAME_LOCATION_BONUS = 0.08


@dataclass(frozen=True)
class SimilarMatch:
    id: int
    reference: str
    title: str
    status: str
    location: str
    score: float
    shared_terms: tuple[str, ...]
    same_location: bool

    @property
    def reason(self) -> str:
        parts = []
        if self.shared_terms:
            parts.append("shared terms: " + ", ".join(self.shared_terms[:4]))
        if self.same_location:
            parts.append("same location")
        return "; ".join(parts) or "similar wording"


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def similarity_score(text_a: str, text_b: str) -> float:
    """0..1 score mixing token overlap (60%) and character similarity (40%)."""
    na, nb = normalise(text_a), normalise(text_b)
    if not na or not nb:
        return 0.0
    token_part = _jaccard(set(tokenize(na)), set(tokenize(nb)))
    char_part = SequenceMatcher(None, na, nb).ratio()
    return round(0.6 * token_part + 0.4 * char_part, 4)


def find_similar(
    title: str,
    description: str,
    location: str,
    candidates: Iterable[dict],
    limit: int = 3,
    threshold: float = SIMILAR_THRESHOLD,
) -> list[SimilarMatch]:
    """Return up to ``limit`` existing complaints that look like the new one."""
    query = f"{title} {description}"
    query_tokens = set(tokenize(query))
    results: list[SimilarMatch] = []
    for cand in candidates:
        cand_text = f"{cand.get('title', '')} {cand.get('description', '')}"
        score = similarity_score(query, cand_text)
        same_loc = bool(location) and normalise(location) == normalise(cand.get("location", ""))
        if same_loc:
            score = min(1.0, score + SAME_LOCATION_BONUS)
        if score < threshold:
            continue
        shared = tuple(sorted(query_tokens & set(tokenize(cand_text))))
        results.append(
            SimilarMatch(
                id=int(cand["id"]),
                reference=str(cand.get("reference") or ""),
                title=str(cand.get("title", "")),
                status=str(cand.get("status", "")),
                location=str(cand.get("location", "")),
                score=round(score, 3),
                shared_terms=shared,
                same_location=same_loc,
            )
        )
    results.sort(key=lambda m: (-m.score, m.id))
    return results[:limit]
