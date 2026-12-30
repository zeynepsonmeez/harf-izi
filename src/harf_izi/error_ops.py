"""Hata türleri ve her birinin referans metindeki bir konuma nasıl uygulanacağı.

Her hata türü iki fonksiyondan oluşur:

- ``opportunity(ref, i)``: Bu konumda bu hata yapılabilir mi? 0 ise yapılamaz; pozitif
  bir sayı, hata oranının bu konumda hangi ağırlıkla uygulanacağıdır.
- ``apply(ref, i, rng)``: Hatayı üretir ve bir ``Edit`` döndürür.

Oranlar "fırsat başına olasılık"tır: örneğin ``unlu_karismasi`` oranı, metindeki her
ünlünün karıştırılma olasılığıdır.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable

from .turkish import (
    DIACRITIC_LOSS,
    SENTENCE_END,
    SEPARATE_WORDS,
    VISUAL_CONFUSIONS,
    VOICING_PAIRS,
    VOWELS,
    is_letter,
    is_upper,
    match_case,
    tr_lower,
    vowel_candidates,
)

RISK_TYPES = (
    "harf_atlama",
    "harf_ekleme",
    "yer_degistirme",
    "unlu_karismasi",
    "gorsel_karisma",
    "bitisik_ayri",
)
CONFOUNDER_TYPES = ("unsuz_benzesmesi", "g_yumusak", "aksan_kaybi", "yazim_kurali")
ERROR_TYPES = RISK_TYPES + CONFOUNDER_TYPES

# Sözcük içini bölme fırsatı çok sık olduğu için, sözcük birleştirmeye göre daha düşük
# ağırlıkla uygulanır.
SPLIT_WEIGHT = 0.25


@dataclass(frozen=True)
class Edit:
    consume: int  # referanstan tüketilen karakter sayısı (0 = araya ekleme)
    hyp: str  # yazılan metne giren karşılık


@dataclass(frozen=True)
class ErrorOp:
    opportunity: Callable[[str, int], float]
    apply: Callable[[str, int, random.Random], Edit]


def _low(ref: str, i: int) -> str:
    return tr_lower(ref[i])


def _next_word(ref: str, i: int) -> str:
    """``i`` konumundaki boşluktan sonra gelen sözcük (noktalama olmadan, küçük harf)."""
    j = i + 1
    while j < len(ref) and ref[j] != " ":
        j += 1
    return tr_lower(ref[i + 1 : j].strip(".,!?;:'\""))


def _word_bounds(ref: str, i: int) -> tuple[int, int]:
    start = i
    while start > 0 and is_letter(ref[start - 1]):
        start -= 1
    end = i
    while end < len(ref) and is_letter(ref[end]):
        end += 1
    return start, end


def _is_sentence_start(ref: str, i: int) -> bool:
    j = i - 1
    while j >= 0 and ref[j] == " ":
        j -= 1
    return j < 0 or ref[j] in SENTENCE_END


# --- Risk ile ilişkili hatalar ---------------------------------------------------------


def _letter_opp(ref: str, i: int) -> float:
    return 1.0 if is_letter(ref[i]) else 0.0


def _omit(ref: str, i: int, rng: random.Random) -> Edit:
    return Edit(1, "")


def _insert_opp(ref: str, i: int) -> float:
    # Yalnızca iki harf arasına ekleme yapılır (sözcük başına değil).
    return 1.0 if i > 0 and is_letter(ref[i]) and is_letter(ref[i - 1]) else 0.0


def _insert(ref: str, i: int, rng: random.Random) -> Edit:
    # Yarı yarıya: önceki harfi tekrarlama ya da sıradaki harfi erken yazma.
    extra = ref[i - 1] if rng.random() < 0.5 else ref[i]
    return Edit(0, tr_lower(extra))


def _transpose_opp(ref: str, i: int) -> float:
    if i + 1 < len(ref) and is_letter(ref[i]) and is_letter(ref[i + 1]):
        return 1.0 if _low(ref, i) != _low(ref, i + 1) else 0.0
    return 0.0


def _transpose(ref: str, i: int, rng: random.Random) -> Edit:
    a, b = ref[i], ref[i + 1]
    return Edit(2, match_case(a, tr_lower(b)) + match_case(b, tr_lower(a)))


def _vowel_opp(ref: str, i: int) -> float:
    return 1.0 if _low(ref, i) in VOWELS else 0.0


def _vowel(ref: str, i: int, rng: random.Random) -> Edit:
    return Edit(1, match_case(ref[i], rng.choice(vowel_candidates(ref[i]))))


def _visual_opp(ref: str, i: int) -> float:
    return 1.0 if _low(ref, i) in VISUAL_CONFUSIONS else 0.0


def _visual(ref: str, i: int, rng: random.Random) -> Edit:
    return Edit(1, match_case(ref[i], VISUAL_CONFUSIONS[_low(ref, i)]))


def _segment_opp(ref: str, i: int) -> float:
    if ref[i] == " ":
        prev_ok = i > 0 and is_letter(ref[i - 1])
        return 1.0 if prev_ok and _next_word(ref, i) not in SEPARATE_WORDS else 0.0
    if is_letter(ref[i]):
        start, end = _word_bounds(ref, i)
        return SPLIT_WEIGHT if i - start >= 2 and end - i >= 2 else 0.0
    return 0.0


def _segment(ref: str, i: int, rng: random.Random) -> Edit:
    if ref[i] == " ":
        return Edit(1, "")  # iki sözcüğü bitişik yazma
    return Edit(0, " ")  # sözcüğü bölme


# --- Yanıltıcı (disleksi dışı) hatalar --------------------------------------------------


def _voicing_opp(ref: str, i: int) -> float:
    return 1.0 if _low(ref, i) in VOICING_PAIRS else 0.0


def _voicing(ref: str, i: int, rng: random.Random) -> Edit:
    return Edit(1, match_case(ref[i], VOICING_PAIRS[_low(ref, i)]))


def _soft_g_opp(ref: str, i: int) -> float:
    return 1.0 if _low(ref, i) == "ğ" else 0.0


def _diacritic_opp(ref: str, i: int) -> float:
    return 1.0 if _low(ref, i) in DIACRITIC_LOSS else 0.0


def _diacritic(ref: str, i: int, rng: random.Random) -> Edit:
    return Edit(1, match_case(ref[i], DIACRITIC_LOSS[_low(ref, i)]))


def _rule_opp(ref: str, i: int) -> float:
    if ref[i] == " ":
        return 1.0 if _next_word(ref, i) in SEPARATE_WORDS else 0.0
    if ref[i] == "'":
        return 1.0
    if is_upper(ref[i]) and _is_sentence_start(ref, i):
        return 1.0
    return 0.0


def _rule(ref: str, i: int, rng: random.Random) -> Edit:
    if ref[i] in " '":
        return Edit(1, "")  # "ben de" -> "bende", "Ali'nin" -> "Alinin"
    return Edit(1, tr_lower(ref[i]))  # cümle başını küçük harfle yazma


OPS: dict[str, ErrorOp] = {
    "harf_atlama": ErrorOp(_letter_opp, _omit),
    "harf_ekleme": ErrorOp(_insert_opp, _insert),
    "yer_degistirme": ErrorOp(_transpose_opp, _transpose),
    "unlu_karismasi": ErrorOp(_vowel_opp, _vowel),
    "gorsel_karisma": ErrorOp(_visual_opp, _visual),
    "bitisik_ayri": ErrorOp(_segment_opp, _segment),
    "unsuz_benzesmesi": ErrorOp(_voicing_opp, _voicing),
    "g_yumusak": ErrorOp(_soft_g_opp, _omit),
    "aksan_kaybi": ErrorOp(_diacritic_opp, _diacritic),
    "yazim_kurali": ErrorOp(_rule_opp, _rule),
}

assert set(OPS) == set(ERROR_TYPES)
