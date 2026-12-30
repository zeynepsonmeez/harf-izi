"""Sentetik çocuk profilleri ve temiz metne hata ekleme."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .error_ops import ERROR_TYPES, OPS

LABELS = ("tipik", "riskli")


@dataclass
class Child:
    grade: int
    label: str
    rates: dict[str, float]
    focal_types: list[str] = field(default_factory=list)
    confounders: list[str] = field(default_factory=list)


def validate_config(cfg: dict) -> None:
    unknown = set(cfg["base_rates"]["oranlar"]) ^ set(ERROR_TYPES)
    if unknown:
        raise ValueError(f"base_rates hata türleriyle uyuşmuyor: {sorted(unknown)}")
    for t in cfg["risk"]["focal_types"] + cfg["grade_multiplier"].get("sinifla_azalmayan", []):
        if t not in ERROR_TYPES:
            raise ValueError(f"Bilinmeyen hata türü: {t}")
    for name, c in cfg["confounders"].items():
        for t in c["multipliers"]:
            if t not in ERROR_TYPES:
                raise ValueError(f"{name}: bilinmeyen hata türü {t}")


def sample_child(cfg: dict, grade: int, label: str, rng: random.Random) -> Child:
    if label not in LABELS:
        raise ValueError(f"Bilinmeyen etiket: {label}")
    base = cfg["base_rates"]["oranlar"]
    gm = cfg["grade_multiplier"]
    child_level = rng.lognormvariate(0, cfg["child_variability_sigma"])
    flat = set(gm.get("sinifla_azalmayan", []))
    rates = {
        t: base[t] * child_level * (1.0 if t in flat else gm["carpanlar"][grade]) for t in ERROR_TYPES
    }

    focal: list[str] = []
    if label == "riskli":
        risk = cfg["risk"]
        overlap = cfg["overlap"]
        focal = rng.sample(risk["focal_types"], rng.randint(*risk["focal_count"]))
        for t in risk["focal_types"]:
            m = rng.uniform(*risk["focal_multiplier"]) if t in focal else risk["other_multiplier"]
            rates[t] *= 1 + (m - 1) * (1 - overlap)

    confounders: list[str] = []
    for name, c in cfg["confounders"].items():
        if rng.random() < c["prob"]:
            confounders.append(name)
            for t, m in c["multipliers"].items():
                rates[t] *= m

    return Child(grade, label, rates, focal, confounders)


def _choose(candidates: list[tuple[str, float]], rng: random.Random) -> str | None:
    total = sum(p for _, p in candidates)
    if total <= 0:
        return None
    u = rng.random() * max(total, 1.0)
    acc = 0.0
    for t, p in candidates:
        acc += p
        if u < acc:
            return t
    return None


def corrupt(reference: str, rates: dict[str, float], rng: random.Random) -> tuple[str, list[dict]]:
    """Referans metne hata ekler. Her konumda en fazla bir hata uygulanır.

    Döndürür: (yazılan metin, hata kaydı). Hata kaydındaki ``pos`` referans metindeki
    konumdur; ``apply_errors(reference, errors)`` yazılan metni birebir geri üretir.
    """
    out: list[str] = []
    errors: list[dict] = []
    i = 0
    while i < len(reference):
        candidates = []
        for t in ERROR_TYPES:
            r = rates.get(t, 0.0)
            if r > 0:
                w = OPS[t].opportunity(reference, i)
                if w > 0:
                    candidates.append((t, r * w))
        chosen = _choose(candidates, rng)
        if chosen is None:
            out.append(reference[i])
            i += 1
            continue
        edit = OPS[chosen].apply(reference, i, rng)
        errors.append(
            {"type": chosen, "pos": i, "ref": reference[i : i + edit.consume], "hyp": edit.hyp}
        )
        out.append(edit.hyp)
        if edit.consume == 0:  # araya ekleme: asıl karakter olduğu gibi yazılır
            out.append(reference[i])
            i += 1
        else:
            i += edit.consume
    return "".join(out), errors


def apply_errors(reference: str, errors: list[dict]) -> str:
    """Hata kaydını referans metne uygulayarak yazılan metni yeniden kurar."""
    out: list[str] = []
    cur = 0
    for e in sorted(errors, key=lambda e: e["pos"]):
        out.append(reference[cur : e["pos"]])
        out.append(e["hyp"])
        cur = e["pos"] + len(e["ref"])
    out.append(reference[cur:])
    return "".join(out)
