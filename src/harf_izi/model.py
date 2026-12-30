"""Model eğitimi, eşik seçimi, değerlendirme ve açıklama."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .features import FEATURE_NAMES, GradeNorm, extract_features

TARGET_SENSITIVITY = 0.90  # taramada riskli çocuğu kaçırmamak öncelikli


def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_xy(rows: list[dict]) -> tuple[pd.DataFrame, np.ndarray]:
    """Özellikleri yalnızca reference, written ve grade'den çıkarır (errors alanı kullanılmaz)."""
    feats = []
    for r in rows:
        f, _ = extract_features(r["reference"], r["written"])
        f["grade"] = r["grade"]
        feats.append(f)
    X = pd.DataFrame(feats, columns=FEATURE_NAMES + ["grade"])
    y = np.array([r["label"] == "riskli" for r in rows], dtype=int)
    return X, y


def make_models() -> dict[str, Pipeline]:
    return {
        "lojistik_regresyon": Pipeline(
            [("norm", GradeNorm()), ("scale", StandardScaler()), ("clf", LogisticRegression(max_iter=2000))]
        ),
        "random_forest": Pipeline(
            [("norm", GradeNorm()), ("clf", RandomForestClassifier(n_estimators=300, min_samples_leaf=3, random_state=0))]
        ),
    }


def choose_threshold(y: np.ndarray, p: np.ndarray, target: float = TARGET_SENSITIVITY) -> float:
    """Duyarlılığı en az ``target`` olan en yüksek eşik (doğrulama setinde seçilir)."""
    for thr in sorted(set(np.round(p, 4)), reverse=True):
        if ((p >= thr) & (y == 1)).sum() / max((y == 1).sum(), 1) >= target:
            return float(thr)
    return 0.0


def evaluate(y: np.ndarray, p: np.ndarray, thr: float) -> dict:
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "esik": round(thr, 4),
        "duyarlilik": tp / max(tp + fn, 1),
        "ozgulluk": tn / max(tn + fp, 1),
        "ppv": tp / max(tp + fp, 1),
        "npv": tn / max(tn + fn, 1),
        "f1": f1_score(y, pred, zero_division=0),
        "roc_auc": roc_auc_score(y, p),
        "pr_auc": average_precision_score(y, p),
        "karisiklik": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def explain(model: Pipeline, X: pd.DataFrame, top: int = 3) -> list[tuple[str, float]]:
    """Lojistik regresyonda skoru en çok yükselten özellikler (standart özellik × katsayı)."""
    clf = model.named_steps["clf"]
    if not hasattr(clf, "coef_"):
        return []
    z = model.named_steps["scale"].transform(model.named_steps["norm"].transform(X))[0]
    contrib = pd.Series(z * clf.coef_[0], index=FEATURE_NAMES).sort_values(ascending=False)
    return [(name, float(v)) for name, v in contrib.head(top).items() if v > 0]
