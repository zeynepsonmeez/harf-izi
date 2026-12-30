"""Lojistik regresyon ve random forest'ı eğitir, eşiği doğrulama setinde seçer, test setlerinde raporlar.

Kullanım:
    python scripts/train_model.py                       # data/generated
    python scripts/train_model.py --data data/generated/overlap05 --tag overlap05

Çıktılar: models/<tag>.joblib (git'e girmez), reports/metrikler_<tag>.json ve .md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harf_izi.model import build_xy, choose_threshold, evaluate, load_jsonl, make_models  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = "lojistik_regresyon"  # açıklanabilir olduğu için arayüzde ana model


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "generated")
    parser.add_argument("--tag", default="ana")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    sets = {}
    for name in ("train", "val", "test", "test_gercekci"):
        path = args.data / f"{name}.jsonl"
        if path.exists():
            print(f"Özellik çıkarılıyor: {name}")
            sets[name] = build_xy(load_jsonl(path))

    X_tr, y_tr = sets["train"]
    X_val, y_val = sets["val"]
    results, bundles = {}, {}
    for model_name, model in make_models().items():
        model.fit(X_tr, y_tr)
        thr = choose_threshold(y_val, model.predict_proba(X_val)[:, 1])
        results[model_name] = {
            s: evaluate(y, model.predict_proba(X)[:, 1], thr) for s, (X, y) in sets.items() if s != "train"
        }
        bundles[model_name] = {"model": model, "threshold": thr}

    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump({"primary": PRIMARY, "models": bundles, "data": str(args.data)}, ROOT / "models" / f"{args.tag}.joblib")

    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    with open(reports / f"metrikler_{args.tag}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    lines = [
        f"# Model metrikleri ({args.tag})",
        "",
        f"Veri: `{args.data.relative_to(ROOT) if args.data.is_relative_to(ROOT) else args.data}`. "
        "Eşik doğrulama setinde duyarlılık ≥ 0,90 olacak şekilde seçildi.",
        "",
        "> ⚠️ Sentetik veri sonuçlarıdır; gerçek çocuklardaki başarıyı göstermez.",
        "",
        "| Model | Set | Duyarlılık | Özgüllük | PPV | F1 | ROC-AUC | PR-AUC | TN/FP/FN/TP |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for model_name, by_set in results.items():
        for s, m in by_set.items():
            k = m["karisiklik"]
            lines.append(
                f"| {model_name} | {s} | {m['duyarlilik']:.3f} | {m['ozgulluk']:.3f} | {m['ppv']:.3f} | "
                f"{m['f1']:.3f} | {m['roc_auc']:.3f} | {m['pr_auc']:.3f} | {k['tn']}/{k['fp']}/{k['fn']}/{k['tp']} |"
            )
    (reports / f"metrikler_{args.tag}.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
