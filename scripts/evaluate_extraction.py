"""Hata çıkarım motorunu (hizalama + sınıflandırma) üretecin cevap anahtarına göre değerlendirir.

Tür bazında sayım uyumu: her diktede bulunan ve gerçek hata sayıları karşılaştırılır.
Kullanım: python scripts/evaluate_extraction.py [--data data/generated/test.jsonl]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harf_izi.align import extract_errors  # noqa: E402
from harf_izi.model import load_jsonl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "generated" / "test.jsonl")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    tp, pred, true = Counter(), Counter(), Counter()
    for r in load_jsonl(args.data):
        t = Counter(e["type"] for e in r["errors"])
        p = Counter(e["type"] for e in extract_errors(r["reference"], r["written"]) if e["type"] != "noktalama")
        tp += t & p
        pred += p
        true += t

    lines = [
        "# Hata çıkarım motoru değerlendirmesi",
        "",
        f"Veri: `{args.data.name}`. Tür bazında sayım uyumu (her diktede min(bulunan, gerçek)).",
        "",
        "| Hata türü | Gerçek | Bulunan | Kesinlik | Duyarlılık |",
        "|---|---|---|---|---|",
    ]
    for t in sorted(set(true) | set(pred), key=lambda t: -true[t]):
        prec = tp[t] / pred[t] if pred[t] else float("nan")
        rec = tp[t] / true[t] if true[t] else float("nan")
        lines.append(f"| {t} | {true[t]} | {pred[t]} | {prec:.3f} | {rec:.3f} |")
    total_p = sum(tp.values()) / max(sum(pred.values()), 1)
    total_r = sum(tp.values()) / max(sum(true.values()), 1)
    lines.append(f"| **Toplam** | {sum(true.values())} | {sum(pred.values())} | {total_p:.3f} | {total_r:.3f} |")

    out = ROOT / "reports" / "hata_cikarimi.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
