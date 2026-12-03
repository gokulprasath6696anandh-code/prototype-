"""Lightweight machine-learning category classifier (scikit-learn).

A TF-IDF + Logistic Regression pipeline trained at start-up on the small
labelled dataset in ``data/training_data.csv``. The dataset is hand-written
and synthetic, so the reported accuracy is an indicator, not a guarantee of
real-world performance. The UI labels every ML output as such.
"""
from __future__ import annotations

import csv
import threading
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline

from . import config
from .textutil import tokens_with_bigrams

TRAIN_CSV = config.DATA_DIR / "training_data.csv"
HOLDOUT_CSV = config.DATA_DIR / "holdout_data.csv"


def _read_csv(path: Path) -> tuple[list[str], list[str]]:
    texts, labels = [], []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            texts.append(row["text"])
            labels.append(row["category"])
    return texts, labels


def _build_pipeline() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(analyzer=tokens_with_bigrams, sublinear_tf=True)),
        ("clf", LogisticRegression(C=20, max_iter=2000)),
    ])


@dataclass
class MLPrediction:
    category: str
    confidence: float
    probabilities: dict[str, float]


class CategoryModel:
    def __init__(self, train_csv: Path = TRAIN_CSV):
        self.texts, self.labels = _read_csv(train_csv)
        self.pipeline = _build_pipeline().fit(self.texts, self.labels)

    @property
    def classes(self) -> list[str]:
        return list(self.pipeline.classes_)

    def predict(self, text: str) -> MLPrediction:
        probs = self.pipeline.predict_proba([text])[0]
        ranked = sorted(zip(self.classes, probs), key=lambda kv: kv[1], reverse=True)
        return MLPrediction(
            category=ranked[0][0],
            confidence=float(ranked[0][1]),
            probabilities={c: float(p) for c, p in ranked},
        )


_model: CategoryModel | None = None
_lock = threading.Lock()


def get_model() -> CategoryModel | None:
    """Return the shared trained model, or ``None`` if training is impossible
    (missing dataset etc.). Callers must handle ``None`` gracefully."""
    global _model
    if _model is None:
        with _lock:
            if _model is None:
                try:
                    _model = CategoryModel()
                except Exception:  # noqa: BLE001 - degrade to rules-only
                    return None
    return _model


def evaluate() -> dict:
    """Honest, reproducible evaluation numbers for the model card."""
    texts, labels = _read_csv(TRAIN_CSV)
    cv = StratifiedKFold(n_splits=4, shuffle=True, random_state=7)
    cv_scores = cross_val_score(_build_pipeline(), texts, labels, cv=cv, scoring="accuracy")
    h_texts, h_labels = _read_csv(HOLDOUT_CSV)
    model = CategoryModel()
    preds = [model.predict(t).category for t in h_texts]
    hold_acc = sum(p == y for p, y in zip(preds, h_labels)) / len(h_labels)
    return {
        "n_train": len(texts),
        "n_classes": len(set(labels)),
        "cv_accuracy": float(cv_scores.mean()),
        "n_holdout": len(h_labels),
        "holdout_accuracy": float(hold_acc),
    }
