"""Referans metin ile yazılan metni hizalayıp farkları hata türlerine ayırır.

Hizalama Damerau-Levenshtein (bitişik harf yer değiştirmeli, OSA) ile karakter düzeyinde yapılır.
Karşılaştırma küçük harfe çevrilmiş metinler üzerindedir; cümle başı büyük harf hatası
ayrıca kontrol edilir. Hata türleri, sentetik üretecin türleriyle aynıdır (``error_ops``);
üretecin üretmediği harf değişimleri ``diger_degistirme``, noktalama farkları ``noktalama``
olarak etiketlenir (noktalama özelliklere katılmaz).
"""

from __future__ import annotations

from .error_ops import next_word
from .turkish import (
    DIACRITIC_LOSS,
    DIACRITIC_PARTNER,
    SEPARATE_WORDS,
    SENTENCE_END,
    VISUAL_CONFUSIONS,
    VOICING_PAIRS,
    VOWELS,
    is_upper,
    tr_lower,
)

PUNCT = set(".,!?;:\"")
CORRECT = "dogru"
EXTRA_TYPES = ("diger_degistirme", "noktalama")

_INF = 10**9


def normalize_written(text: str) -> str:
    """Elle girilen metindeki fazla boşlukları temizler."""
    return " ".join(text.split())


def _distance_table(r: str, w: str, band: int) -> list[list[int]]:
    n, m = len(r), len(w)
    d = [[_INF] * (m + 1) for _ in range(n + 1)]
    for j in range(min(m, band) + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        lo, hi = max(0, i - band), min(m, i + band)
        row, prev = d[i], d[i - 1]
        if lo == 0:
            row[0] = i
        for j in range(max(1, lo), hi + 1):
            best = prev[j - 1] + (r[i - 1] != w[j - 1])
            if prev[j] + 1 < best:
                best = prev[j] + 1
            if row[j - 1] + 1 < best:
                best = row[j - 1] + 1
            if (
                i > 1
                and j > 1
                and r[i - 1] == w[j - 2]
                and r[i - 2] == w[j - 1]
                and r[i - 1] != r[i - 2]
                and d[i - 2][j - 2] + 1 < best
            ):
                best = d[i - 2][j - 2] + 1
            row[j] = best
    return d


def _sentence_start(ref: str, i: int) -> bool:
    j = i - 1
    while j >= 0 and ref[j] == " ":
        j -= 1
    return j < 0 or ref[j] in SENTENCE_END


def _classify_sub(a: str, b: str) -> str:
    if a in PUNCT or b in PUNCT:
        return "noktalama"
    if " " in (a, b):
        return "bitisik_ayri"
    if "'" in (a, b):
        return "yazim_kurali"
    if VISUAL_CONFUSIONS.get(a) == b:
        return "gorsel_karisma"
    if DIACRITIC_LOSS.get(a) == b or DIACRITIC_LOSS.get(b) == a or DIACRITIC_PARTNER.get(a) == b:
        return "aksan_kaybi"
    if VOICING_PAIRS.get(a) == b:
        return "unsuz_benzesmesi"
    if a in VOWELS and b in VOWELS:
        return "unlu_karismasi"
    return "diger_degistirme"


def _classify_del(ref: str, i: int) -> str:
    a = tr_lower(ref[i])
    if a in PUNCT:
        return "noktalama"
    if a == " ":
        return "yazim_kurali" if next_word(ref, i) in SEPARATE_WORDS else "bitisik_ayri"
    if a == "'":
        return "yazim_kurali"
    if a == "ğ":
        return "g_yumusak"
    return "harf_atlama"


def _classify_ins(b: str) -> str:
    if b in PUNCT:
        return "noktalama"
    if b == " ":
        return "bitisik_ayri"
    return "harf_ekleme"


def align(reference: str, written: str) -> list[dict]:
    """Hizalama işlemlerini sırayla döndürür.

    Her işlem: ``{"type", "pos", "ref", "hyp"}``. ``pos`` referanstaki konumdur;
    doğru eşleşmeler ``type == "dogru"`` ile döner (arayüzde metni yeniden çizmek için).
    """
    written = normalize_written(written)
    r, w = tr_lower(reference), tr_lower(written)
    n, m = len(r), len(w)
    band = max(20, abs(n - m) + 10)
    d = _distance_table(r, w, band)
    if d[n][m] >= _INF:  # bant yetmedi: tam tablo
        d = _distance_table(r, w, max(n, m))

    ops: list[dict] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and r[i - 1] == w[j - 1] and d[i][j] == d[i - 1][j - 1]:
            pos = i - 1
            if is_upper(reference[pos]) and not is_upper(written[j - 1]) and _sentence_start(reference, pos):
                t = "yazim_kurali"
            else:
                t = CORRECT
            ops.append({"type": t, "pos": pos, "ref": reference[pos], "hyp": written[j - 1]})
            i, j = i - 1, j - 1
        elif (
            i > 1
            and j > 1
            and r[i - 1] == w[j - 2]
            and r[i - 2] == w[j - 1]
            and r[i - 1] != r[i - 2]
            and d[i][j] == d[i - 2][j - 2] + 1
        ):
            ops.append({"type": "yer_degistirme", "pos": i - 2, "ref": reference[i - 2 : i], "hyp": written[j - 2 : j]})
            i, j = i - 2, j - 2
        elif i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + 1:
            t = _classify_sub(r[i - 1], w[j - 1])
            ops.append({"type": t, "pos": i - 1, "ref": reference[i - 1], "hyp": written[j - 1]})
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            ops.append({"type": _classify_del(reference, i - 1), "pos": i - 1, "ref": reference[i - 1], "hyp": ""})
            i -= 1
        else:
            ops.append({"type": _classify_ins(w[j - 1]), "pos": i, "ref": "", "hyp": written[j - 1]})
            j -= 1
    ops.reverse()
    return ops


def edit_distance(a: str, b: str) -> int:
    """Damerau-Levenshtein (OSA) uzaklığı; büyük/küçük harf duyarlı."""
    return _distance_table(a, b, max(len(a), len(b)))[len(a)][len(b)]


def extract_errors(reference: str, written: str) -> list[dict]:
    """Yalnızca hataları döndürür (doğru eşleşmeler hariç)."""
    return [op for op in align(reference, written) if op["type"] != CORRECT]
