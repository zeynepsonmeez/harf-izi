"""Sentetik dikte veri setini üretir: data/generated/{train,val,test}.jsonl + meta.json

Kullanım:
    python scripts/generate_dataset.py
    python scripts/generate_dataset.py --overlap 0.5 --out data/generated/overlap05
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harf_izi.error_ops import RISK_TYPES  # noqa: E402
from harf_izi.generator import validate_config  # noqa: E402
from harf_izi.sentences import load_sentences  # noqa: E402
from harf_izi.split import SPLITS, generate_split, split_sentences  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "profiles.yaml")
    parser.add_argument("--sentences", type=Path, default=ROOT / "data" / "sentences")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "generated")
    parser.add_argument("--seed", type=int, help="yapılandırmadaki seed'i geçersiz kılar")
    parser.add_argument("--overlap", type=float, help="profil örtüşmesi (0-1)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if args.seed is not None:
        cfg["seed"] = args.seed
    if args.overlap is not None:
        cfg["overlap"] = args.overlap
    validate_config(cfg)

    rng = random.Random(cfg["seed"])
    splits = split_sentences(load_sentences(args.sentences), cfg["splits"], rng)
    args.out.mkdir(parents=True, exist_ok=True)

    # (çıktı adı, cümle havuzu, örnek sayısı, riskli oranı); ek test setleri test cümlelerini kullanır.
    jobs = [(n, splits[n], cfg["dictations_per_split"][n], cfg["risk_ratio"][n]) for n in SPLITS]
    for name, spec in cfg.get("extra_test_sets", {}).get("setler", {}).items():
        jobs.append((name, splits["test"], spec["n"], spec["risk_ratio"]))

    summary = {}
    for name, pools, n, risk_ratio in jobs:
        samples = list(generate_split(name, pools, n, risk_ratio, cfg, rng))
        with open(args.out / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for s in samples:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")

        by_label = Counter(s["label"] for s in samples)
        types = Counter(e["type"] for s in samples for e in s["errors"])
        mean_risk = {
            label: round(
                sum(sum(e["type"] in RISK_TYPES for e in s["errors"]) for s in samples if s["label"] == label)
                / max(by_label[label], 1),
                2,
            )
            for label in ("tipik", "riskli")
        }
        summary[name] = {
            "ornek": len(samples),
            "etiket": dict(by_label),
            "cumle": {g: len(rows) for g, rows in pools.items()},
            "ortalama_risk_hatasi": mean_risk,
            "hata_turleri": dict(types.most_common()),
        }
        print(f"{name:>5}: {len(samples)} dikte, {dict(by_label)}, "
              f"cümle/sınıf {summary[name]['cumle']}, ort. risk hatası {mean_risk}")

    meta = {
        "config": cfg,
        "sentence_split": {n: {g: [sid for sid, _ in rows] for g, rows in splits[n].items()} for n in SPLITS},
        "summary": summary,
    }
    with open(args.out / "meta.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"Yazıldı: {args.out}")


if __name__ == "__main__":
    main()
