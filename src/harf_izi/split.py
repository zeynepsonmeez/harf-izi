"""Cümle bazlı eğitim/doğrulama/test ayrımı ve dikte örneklerinin üretimi.

Ayrım cümle düzeyinde yapılır: aynı temiz cümleden üretilen örnekler yalnızca tek bir
bölümde bulunur. Aksi halde model test cümlelerini eğitimde görmüş olur (veri sızıntısı).
"""

from __future__ import annotations

import random
from collections.abc import Iterator

from .generator import corrupt, sample_child

SPLITS = ("train", "val", "test")


def split_sentences(
    pools: dict[int, list[tuple[str, str]]], ratios: dict[str, float], rng: random.Random
) -> dict[str, dict[int, list[tuple[str, str]]]]:
    """Her sınıfın cümlelerini ayrı ayrı bölümlere ayırır (sınıf dengesi korunur)."""
    out: dict[str, dict[int, list[tuple[str, str]]]] = {s: {} for s in SPLITS}
    for grade, rows in sorted(pools.items()):
        rows = sorted(rows)
        rng.shuffle(rows)
        n = len(rows)
        n_val = max(1, round(n * ratios["val"]))
        n_test = max(1, round(n * ratios["test"]))
        n_train = n - n_val - n_test
        if n_train < 1:
            raise ValueError(f"{grade}. sınıf için cümle sayısı bölmeye yetmiyor ({n})")
        out["train"][grade] = rows[:n_train]
        out["val"][grade] = rows[n_train : n_train + n_val]
        out["test"][grade] = rows[n_train + n_val :]
    return out


def generate_split(
    name: str,
    pools: dict[int, list[tuple[str, str]]],
    n: int,
    risk_ratio: float,
    cfg: dict,
    rng: random.Random,
) -> Iterator[dict]:
    """Bir bölüm için ``n`` dikte örneği üretir; riskli oranı tam olarak ``risk_ratio``dur."""
    n_risk = round(n * risk_ratio)
    labels = ["riskli"] * n_risk + ["tipik"] * (n - n_risk)
    rng.shuffle(labels)
    grades = sorted(pools)
    lo, hi = cfg["sentences_per_dictation"]
    for j, label in enumerate(labels):
        grade = rng.choice(grades)
        pool = pools[grade]
        chosen = rng.sample(pool, min(rng.randint(lo, hi), len(pool)))
        reference = " ".join(text for _, text in chosen)
        child = sample_child(cfg, grade, label, rng)
        written, errors = corrupt(reference, child.rates, rng)
        yield {
            "id": f"{name}_{j:05d}",
            "split": name,
            "grade": grade,
            "label": label,
            "reference": reference,
            "written": written,
            "errors": errors,
            "sentence_ids": [sid for sid, _ in chosen],
            "meta": {"focal_types": child.focal_types, "confounders": child.confounders},
        }
