"""Dikte cümle havuzunu okuma ve cümle özelliklerini çıkarma."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from .turkish import SEPARATE_WORDS, VISUAL_CONFUSIONS, VOWELS, is_letter, tr_lower

ALLOWED_PUNCT = set(" .,!?'")


def load_sentences(directory: Path) -> dict[int, list[tuple[str, str]]]:
    """``grade{N}.tsv`` dosyalarını okur: {sınıf: [(id, cümle), ...]}."""
    pools: dict[int, list[tuple[str, str]]] = {}
    for path in sorted(Path(directory).glob("grade*.tsv")):
        grade = int(re.search(r"grade(\d+)", path.name).group(1))
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        pools[grade] = [(r["id"].strip(), r["cumle"].strip()) for r in rows if r["cumle"].strip()]
    if not pools:
        raise FileNotFoundError(f"{directory} içinde grade*.tsv bulunamadı")
    return pools


def sentence_features(text: str) -> dict:
    """Cümlenin hata fırsatlarıyla ilgili özellikleri (havuz dengesini kontrol etmek için)."""
    low = tr_lower(text)
    words = re.findall(r"[^\s.,!?]+", low)
    letters = [c for c in low if is_letter(c)]
    return {
        "sozcuk": len(words),
        "harf": len(letters),
        "ort_sozcuk_uzunlugu": round(len(letters) / max(len(words), 1), 2),
        "unlu": sum(c in VOWELS for c in letters),
        "gorsel_harf": sum(c in VISUAL_CONFUSIONS for c in letters),
        "g_yumusak": low.count("ğ"),
        "kesme": text.count("'"),
        "ayri_yazilan": sum(w in SEPARATE_WORDS for w in words),
        "gecersiz_karakter": sorted({c for c in text if not is_letter(c) and c not in ALLOWED_PUNCT}),
    }
