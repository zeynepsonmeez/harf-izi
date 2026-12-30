"""Hizalanmış hatalardan özellik vektörü ve sınıf düzeyine göre normlama."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from .align import extract_errors
from .error_ops import CONFOUNDER_TYPES, ERROR_TYPES, OPS, RISK_TYPES
from .turkish import is_letter

FEATURE_TYPES = ERROR_TYPES + ("diger_degistirme",)
FEATURE_NAMES = (
    [f"oran_{t}" for t in FEATURE_TYPES]
    + ["toplam_risk_orani", "toplam_yaniltici_orani", "hatali_sozcuk_orani"]
)


def opportunities(reference: str) -> dict[str, float]:
    """Her hata türü için referanstaki fırsat sayısı (üretecin oran tanımıyla aynı)."""
    counts = {t: 0.0 for t in ERROR_TYPES}
    for i in range(len(reference)):
        for t in ERROR_TYPES:
            counts[t] += OPS[t].opportunity(reference, i)
    counts["diger_degistirme"] = float(sum(is_letter(c) for c in reference))
    return counts


def _word_index(reference: str) -> list[int]:
    idx, k = [], 0
    for c in reference:
        idx.append(k)
        if c == " ":
            k += 1
    return idx


def extract_features(reference: str, written: str, errors: list[dict] | None = None) -> tuple[dict, list[dict]]:
    """Özellik sözlüğü ve bulunan hatalar. Oranlar fırsat sayısına bölünür."""
    if errors is None:
        errors = extract_errors(reference, written)
    errors = [e for e in errors if e["type"] in FEATURE_TYPES]
    opp = opportunities(reference)
    letters = max(opp["diger_degistirme"], 1.0)

    counts = {t: 0 for t in FEATURE_TYPES}
    for e in errors:
        counts[e["type"]] += 1

    feats = {f"oran_{t}": counts[t] / max(opp[t], 1.0) for t in FEATURE_TYPES}
    feats["toplam_risk_orani"] = sum(counts[t] for t in RISK_TYPES) / letters
    feats["toplam_yaniltici_orani"] = sum(counts[t] for t in CONFOUNDER_TYPES) / letters

    widx = _word_index(reference)
    n_words = widx[-1] + 1 if widx else 1
    wrong = {widx[min(e["pos"], len(widx) - 1)] for e in errors}
    feats["hatali_sozcuk_orani"] = len(wrong) / n_words
    return feats, errors


class GradeNorm(BaseEstimator, TransformerMixin):
    """Özellikleri, aynı sınıf düzeyindeki TİPİK çocukların dağılımına göre z-skoruna çevirir.

    Girdi: ``grade`` sütunu ve ``FEATURE_NAMES`` sütunları olan DataFrame. ``fit`` sırasında
    yalnızca ``y == 0`` (tipik) örnekler kullanılır; böylece skor "yaşıtlarına göre ne kadar
    farklı" sorusunu yanıtlar.
    """

    def __init__(self, min_std: float = 1e-3):
        self.min_std = min_std

    def fit(self, X: pd.DataFrame, y=None):
        mask = np.ones(len(X), dtype=bool) if y is None else (np.asarray(y) == 0)
        typical = X[mask]
        self.stats_ = {}
        for grade, group in typical.groupby("grade"):
            vals = group[FEATURE_NAMES]
            self.stats_[grade] = (vals.mean(), vals.std(ddof=0).clip(lower=self.min_std))
        self.feature_names_out_ = np.array(FEATURE_NAMES)
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = []
        for _, row in X.iterrows():
            mean, std = self.stats_[row["grade"]]
            out.append(((row[FEATURE_NAMES] - mean) / std).astype(float))
        return pd.DataFrame(out, columns=FEATURE_NAMES, index=X.index)

    def get_feature_names_out(self, input_features=None):
        return self.feature_names_out_
