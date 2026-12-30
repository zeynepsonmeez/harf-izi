import random
from pathlib import Path

import yaml

from harf_izi.generator import apply_errors
from harf_izi.sentences import load_sentences
from harf_izi.split import SPLITS, generate_split, split_sentences

ROOT = Path(__file__).resolve().parents[1]


def load():
    with open(ROOT / "configs" / "profiles.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg, load_sentences(ROOT / "data" / "sentences")


def test_sentences_do_not_leak_between_splits():
    cfg, pools = load()
    splits = split_sentences(pools, cfg["splits"], random.Random(0))
    ids = {s: {sid for rows in splits[s].values() for sid, _ in rows} for s in SPLITS}
    assert not ids["train"] & ids["val"]
    assert not ids["train"] & ids["test"]
    assert not ids["val"] & ids["test"]
    total = sum(len(rows) for rows in pools.values())
    assert sum(len(v) for v in ids.values()) == total
    for s in SPLITS:
        assert set(splits[s]) == set(pools)  # her bölümde her sınıf var


def test_generated_samples_use_only_their_split():
    cfg, pools = load()
    rng = random.Random(1)
    splits = split_sentences(pools, cfg["splits"], rng)
    test_ids = {sid for rows in splits["test"].values() for sid, _ in rows}
    samples = list(generate_split("test", splits["test"], 100, 0.3, cfg, rng))
    assert sum(s["label"] == "riskli" for s in samples) == 30
    for s in samples:
        assert set(s["sentence_ids"]) <= test_ids
        assert all(sid.startswith(f"g{s['grade']}_") for sid in s["sentence_ids"])
        assert apply_errors(s["reference"], s["errors"]) == s["written"]
