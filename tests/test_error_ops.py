import random

import pytest

from harf_izi.error_ops import OPS
from harf_izi.turkish import is_letter, tr_lower, tr_upper, vowel_candidates


def apply_at(op, ref, i, seed=0):
    edit = OPS[op].apply(ref, i, random.Random(seed))
    return ref[:i] + edit.hyp + ref[i + edit.consume :]


def test_turkish_case():
    assert tr_lower("IİŞĞ") == "ıişğ"
    assert tr_upper("ıiçö") == "IİÇÖ"
    assert is_letter("İ") and is_letter("ğ") and not is_letter("'")


def test_vowel_candidates_exclude_diacritic_partner():
    assert "ö" not in vowel_candidates("o")
    assert "i" not in vowel_candidates("ı")
    assert "o" not in vowel_candidates("o")
    assert len(vowel_candidates("a")) == 7


@pytest.mark.parametrize(
    "op, ref, i, expected",
    [
        ("harf_atlama", "kedi", 1, "kdi"),
        ("yer_degistirme", "kedi", 1, "kdei"),
        ("yer_degistirme", "Dedem", 0, "Edde" + "m"),
        ("gorsel_karisma", "bal", 0, "dal"),
        ("gorsel_karisma", "Deniz", 0, "Beniz"),
        ("unsuz_benzesmesi", "kitap", 4, "kitab"),
        ("g_yumusak", "dağ", 2, "da"),
        ("aksan_kaybi", "İzmir", 0, "Izmir"),
        ("aksan_kaybi", "çiçek", 0, "ciçek"),
        ("yazim_kurali", "Ben de geldim.", 3, "Bende geldim."),
        ("yazim_kurali", "Ali'nin topu", 3, "Alinin topu"),
        ("yazim_kurali", "Ali geldi.", 0, "ali geldi."),
        ("bitisik_ayri", "su ver", 2, "suver"),
        ("bitisik_ayri", "kitaplar", 3, "kit aplar"),
    ],
)
def test_ops(op, ref, i, expected):
    assert OPS[op].opportunity(ref, i) > 0
    assert apply_at(op, ref, i) == expected


def test_vowel_confusion_changes_vowel():
    for seed in range(20):
        out = apply_at("unlu_karismasi", "kol", 1, seed)
        assert out[0] == "k" and out[2] == "l"
        assert out[1] not in ("o", "ö")


def test_insertion_between_letters_only():
    assert OPS["harf_ekleme"].opportunity("kedi", 0) == 0
    assert OPS["harf_ekleme"].opportunity("a b", 2) == 0
    out = apply_at("harf_ekleme", "kedi", 2)
    assert len(out) == 5 and out in ("keedi", "keddi")


@pytest.mark.parametrize(
    "op, ref, i",
    [
        ("harf_atlama", "a b", 1),
        ("yer_degistirme", "anne", 1),  # aynı harfler
        ("bitisik_ayri", "Ben de", 3),  # bağlaç -> yazim_kurali'na ait
        ("yazim_kurali", "su ver", 2),  # bağlaç değil
        ("yazim_kurali", "Ali ve Ayşe", 7),  # cümle başı değil
        ("bitisik_ayri", "kedi", 1),  # sözcük kenarına çok yakın
        ("g_yumusak", "dag", 2),
    ],
)
def test_no_opportunity(op, ref, i):
    assert OPS[op].opportunity(ref, i) == 0
