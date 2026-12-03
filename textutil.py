"""Shared text normalisation used by the rule engine, ML model and similarity search."""
from __future__ import annotations

import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

_STOP = set(ENGLISH_STOP_WORDS) | {"please", "issue", "problem", "campus", "since", "also", "kindly"}
# Words that mean the same thing for matching purposes.
_ALIASES = {
    "internet": "wifi", "network": "wifi", "router": "wifi", "broadband": "wifi",
    "laboratory": "lab", "laboratories": "lab", "labs": "lab",
    "restroom": "washroom", "toilet": "washroom", "bathroom": "washroom",
    "dustbin": "bin", "garbage": "trash", "rubbish": "trash", "litter": "trash",
}


def normalise(text: object) -> str:
    """Lower-case and unify spelling variants such as 'Wi-Fi' / 'wi fi' / 'WiFi'."""
    t = str(text or "").lower().replace("’", "'")
    t = re.sub(r"wi[\s-]?fi", "wifi", t)
    t = re.sub(r"\blaborator(?:y|ies)\b", "lab", t)
    return re.sub(r"\s+", " ", t).strip()


def _stem(word: str) -> str:
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    for suffix in ("ing", "ed"):
        if len(word) > 5 and word.endswith(suffix):
            word = word[: -len(suffix)]
            break
    if len(word) > 4 and word.endswith("e"):
        word = word[:-1]
    return word


def tokenize(text: object) -> list[str]:
    """Normalised, stop-word-free, lightly stemmed tokens."""
    out = []
    for raw in re.findall(r"[a-z0-9]+", normalise(text)):
        if raw in _STOP or len(raw) < 2:
            continue
        raw = _ALIASES.get(raw, raw)
        out.append(_ALIASES.get(_stem(raw), _stem(raw)))
    return out


def tokens_with_bigrams(text: object) -> list[str]:
    """Analyzer for scikit-learn: unigrams plus adjacent-token bigrams."""
    toks = tokenize(text)
    return toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
