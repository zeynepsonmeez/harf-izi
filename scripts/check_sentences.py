"""Cümle havuzunu kontrol eder: sayılar, uzunluklar, tekrarlar, geçersiz karakterler, hata fırsatları.

Kullanım: python scripts/check_sentences.py [--dir data/sentences]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harf_izi.sentences import load_sentences, sentence_features  # noqa: E402
from harf_izi.turkish import tr_lower  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=ROOT / "data" / "sentences")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows konsolunda Türkçe karakterler için

    pools = load_sentences(args.dir)
    problems = []
    all_ids = Counter()
    all_texts = Counter()

    print(f"{'sınıf':>5} {'cümle':>6} {'sözcük(min-ort-max)':>20} {'ünlü':>6} {'b/d/m/n':>8} "
          f"{'ğ':>4} {'kesme':>6} {'de/da/ki/mi':>12}")
    for grade, rows in sorted(pools.items()):
        feats = [sentence_features(text) for _, text in rows]
        words = [f["sozcuk"] for f in feats]
        print(f"{grade:>5} {len(rows):>6} "
              f"{min(words):>6}-{sum(words) / len(words):>4.1f}-{max(words):<6}"
              f"{sum(f['unlu'] for f in feats):>9} {sum(f['gorsel_harf'] for f in feats):>8} "
              f"{sum(f['g_yumusak'] for f in feats):>4} {sum(f['kesme'] for f in feats):>6} "
              f"{sum(f['ayri_yazilan'] for f in feats):>12}")
        for (sid, text), f in zip(rows, feats):
            all_ids[sid] += 1
            all_texts[tr_lower(text)] += 1
            if not sid.startswith(f"g{grade}_"):
                problems.append(f"{sid}: id sınıf önekiyle uyuşmuyor (g{grade}_)")
            if f["gecersiz_karakter"]:
                problems.append(f"{sid}: geçersiz karakter {f['gecersiz_karakter']}")
            if text[-1] not in ".!?":
                problems.append(f"{sid}: cümle noktalama ile bitmiyor")

    problems += [f"tekrarlanan id: {i}" for i, n in all_ids.items() if n > 1]
    problems += [f"tekrarlanan cümle: {t}" for t, n in all_texts.items() if n > 1]

    print()
    if problems:
        print("Sorunlar:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("Sorun bulunamadı.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
