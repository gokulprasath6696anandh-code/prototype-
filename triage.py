"""Complaint triage: keyword rules plus the ML classifier, with explanations.

Rule-based decisions (priority, and category when keywords match) are fully
transparent. The ML model only contributes a category when no keyword
matches, or as a second opinion that is shown to the administrator. Every
output carries a list of plain-English reasons.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import config, ml
from .textutil import normalise

ML_MIN_CONFIDENCE = 0.35

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Network / Wi-Fi": (
        "wifi", "internet", "network", "router", "lan", "broadband", "ethernet",
        "hotspot", "bandwidth", "connection", "portal", "online",
    ),
    "Electrical": (
        "electric", "electricity", "power", "light", "lights", "fan", "socket",
        "switch", "switchboard", "wire", "wires", "charging", "charger", "voltage",
        "mcb", "generator", "bulb", "sparking", "air conditioner", "tube light",
    ),
    "Water / Plumbing": (
        "water", "tap", "leak", "leaking", "pipe", "washroom", "toilet", "plumbing",
        "drain", "sewage", "drinking", "geyser", "flush", "urinal", "seepage",
        "clogged", "washbasin", "restroom",
    ),
    "Classroom / Equipment": (
        "projector", "desk", "desks", "chair", "chairs", "bench", "benches", "board",
        "whiteboard", "classroom", "computer", "computers", "lab", "monitor", "printer",
        "microphone", "speaker", "keyboard", "mouse", "smart board", "podium",
    ),
    "Cleanliness": (
        "clean", "cleaning", "garbage", "dustbin", "bin", "waste", "dirty", "sanitation",
        "trash", "litter", "dust", "cobweb", "cockroach", "rats", "smell", "stain",
        "mosquito", "rubbish", "filthy", "unhygienic", "mop", "swept",
    ),
    "Safety / Security": (
        "security", "unsafe", "safety", "lock", "glass", "emergency", "guard", "cctv",
        "fire", "alarm", "extinguisher", "harass", "harassment", "stray", "exit",
        "railing", "accident", "injury", "theft", "stolen", "ragging", "first aid",
        "slippery",
    ),
}

# Priority is checked from most to least severe; the first group that matches wins.
PRIORITY_KEYWORDS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("Critical", "possible safety hazard", (
        "smoke", "fire", "sparking", "spark", "exposed wire", "exposed wires", "flood",
        "flooding", "unsafe", "emergency", "electrocution", "short circuit", "harassment",
        "harass", "ragging", "injury", "gas leak", "collapse",
    )),
    ("High", "service is down or blocked", (
        "not working", "does not work", "doesn't work", "stopped working", "broken",
        "is down", "went down", "no water", "no internet", "no electricity", "no power",
        "power cut", "leak", "leaking", "burst", "blocked", "faulty", "not responding",
        "cannot", "can't",
    )),
    ("Low", "minor or intermittent", (
        "slow", "sometimes", "occasionally", "minor", "small", "cosmetic", "a little",
    )),
)

# Words that appear in many complaints ("computer", "lab", "water") carry half
# weight, so a specific term such as "wifi" is not outvoted by a generic one.
GENERIC_TERMS = frozenset({
    "computer", "computers", "lab", "power", "light", "lights", "water", "board",
    "online", "connection", "portal", "dust", "clean", "bin", "glass", "lock", "exit",
    "switch", "monitor", "mouse", "keyboard", "speaker", "desk", "desks", "chair",
    "chairs", "bench", "benches", "wire", "wires", "smell", "stain", "fire", "guard",
    "alarm", "fan", "pipe", "tap", "drain",
})


def _weight(term: str) -> float:
    return 0.5 if term in GENERIC_TERMS else 1.0


_CATEGORY_PATTERNS = {
    cat: [(term, re.compile(rf"\b{re.escape(term)}\b")) for term in terms]
    for cat, terms in CATEGORY_KEYWORDS.items()
}
_PRIORITY_PATTERNS = [
    (level, reason, [(t, re.compile(rf"\b{re.escape(t)}\b")) for t in terms])
    for level, reason, terms in PRIORITY_KEYWORDS
]


@dataclass
class RuleResult:
    category: str
    priority: str
    scores: dict[str, float]
    matched: list[str]
    priority_terms: list[str]
    ambiguous: bool
    leaders: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


def classify_rules(text: str) -> RuleResult:
    """Keyword-only decision. ``text`` should already be normalised."""
    scores: dict[str, float] = {}
    matched_by_cat: dict[str, list[str]] = {}
    for cat, patterns in _CATEGORY_PATTERNS.items():
        hits = [term for term, pat in patterns if pat.search(text)]
        scores[cat] = sum(_weight(t) for t in hits)
        matched_by_cat[cat] = hits

    reasons: list[str] = []
    best = max(scores.values())
    leaders: list[str] = []
    if best == 0:
        category = config.GENERAL
        ambiguous = False
        matched: list[str] = []
        reasons.append(
            "No category keyword matched, so the report is routed to Campus Administration for review."
        )
    else:
        leaders = [c for c, s in scores.items() if s == best]
        ambiguous = len(leaders) > 1
        category = leaders[0]
        matched = matched_by_cat[category]
        terms = ", ".join(f"'{t}'" for t in matched)
        reasons.append(f"Category {category}: matched {terms} (score {best:g}).")
        if ambiguous:
            others = ", ".join(leaders[1:])
            reasons.append(
                f"Ambiguous: {others} matched equally well. "
                "The ML model is used as a tie-breaker when it agrees with one of them."
            )

    priority, priority_terms = "Medium", []
    for level, why, patterns in _PRIORITY_PATTERNS:
        hits = [term for term, pat in patterns if pat.search(text)]
        if hits:
            priority, priority_terms = level, hits
            reasons.append(f"Priority {level}: mentions {', '.join(repr(h) for h in hits)} ({why}).")
            break
    else:
        reasons.append("Priority Medium: no urgency or outage keywords found, so the default applies.")

    return RuleResult(
        category=category,
        priority=priority,
        scores=scores,
        matched=matched,
        priority_terms=priority_terms,
        ambiguous=ambiguous,
        leaders=leaders,
        reasons=reasons,
    )


@dataclass
class Analysis:
    category: str
    priority: str
    department: str
    category_source: str
    rule_category: str
    ml_category: str | None
    ml_confidence: float | None
    ml_probabilities: dict[str, float] | None
    matched_terms: list[str]
    priority_terms: list[str]
    reasons: list[str]
    ambiguous: bool
    needs_review: bool
    priority_method: str = "Rule-based (keyword severity)"

    @property
    def ml_available(self) -> bool:
        return self.ml_category is not None


def analyze(title: str, description: str) -> Analysis:
    """Full triage for a complaint. Never raises for unknown or odd text."""
    text = normalise(f"{title or ''}. {description or ''}")
    rule = classify_rules(text)
    reasons = [f"[Rule-based] {r}" for r in rule.reasons]

    model = ml.get_model()
    prediction = None
    if model is not None and text.strip():
        prediction = model.predict(text)

    category = rule.category
    if rule.ambiguous and prediction and prediction.category in rule.leaders:
        category = prediction.category
        source = "Keyword tie broken by ML classifier"
        reasons.append(
            f"[ML] Keywords tied between {', '.join(rule.leaders)}; the classifier "
            f"chose '{category}' ({prediction.confidence:.0%} confidence)."
        )
    elif rule.category == config.GENERAL:
        if prediction and prediction.confidence >= ML_MIN_CONFIDENCE:
            category = prediction.category
            source = "ML classifier (no keyword matched)"
            reasons.append(
                f"[ML] No keyword matched, so the model's best guess '{category}' "
                f"({prediction.confidence:.0%} confidence) is used."
            )
        else:
            source = "Fallback: General"
            if prediction:
                reasons.append(
                    f"[ML] Model confidence is too low ({prediction.confidence:.0%}) to pick a category."
                )
    elif prediction and prediction.category == rule.category:
        source = "Keyword rules and ML agree"
        reasons.append(f"[ML] The classifier agrees with '{category}' ({prediction.confidence:.0%} confidence).")
    elif prediction:
        source = "Keyword rules"
        reasons.append(
            f"[ML] The classifier leaned towards '{prediction.category}' "
            f"({prediction.confidence:.0%}); the keyword result was kept. Please review."
        )
    else:
        source = "Keyword rules"
        reasons.append("[ML] Model unavailable; the decision uses keyword rules only.")

    disagree = prediction is not None and rule.category != config.GENERAL and prediction.category != rule.category
    needs_review = (
        category == config.GENERAL
        or rule.ambiguous
        or rule.priority == "Critical"
        or disagree
    )

    return Analysis(
        category=category,
        priority=rule.priority,
        department=config.DEPARTMENT_BY_CATEGORY[category],
        category_source=source,
        rule_category=rule.category,
        ml_category=prediction.category if prediction else None,
        ml_confidence=prediction.confidence if prediction else None,
        ml_probabilities=prediction.probabilities if prediction else None,
        matched_terms=rule.matched,
        priority_terms=rule.priority_terms,
        reasons=reasons,
        ambiguous=rule.ambiguous,
        needs_review=needs_review,
    )
