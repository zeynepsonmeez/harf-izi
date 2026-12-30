import json
from collections import Counter
from pathlib import Path

import pytest

from harf_izi.align import align, extract_errors
from harf_izi.features import FEATURE_NAMES, extract_features

ROOT = Path(__file__).resolve().parents[1]


def types(ref, hyp):
    return [e["type"] for e in extract_errors(ref, hyp)]


@pytest.mark.parametrize(
    "ref, hyp, expected",
    [
        ("Dedem geldi.", "Dedem geldi.", []),
        ("Dedem geldi.", "Bedem geldi.", ["gorsel_karisma"]),
        ("Dedem geldi.", "Dedem gldi.", ["harf_atlama"]),
        ("Dedem geldi.", "Dedem geeldi.", ["harf_ekleme"]),
        ("Dedem geldi.", "Dedem gledi.", ["yer_degistirme"]),
        ("Kedi koştu.", "Kedi koştı.", ["unlu_karismasi"]),
        ("Kitap aldım.", "Kitab aldım.", ["unsuz_benzesmesi"]),
        ("Dağa çıktık.", "Daa çıktık.", ["g_yumusak"]),
        ("Çiçek açtı.", "Cicek açtı.", ["aksan_kaybi", "aksan_kaybi"]),
        ("Ben de geldim.", "Bende geldim.", ["yazim_kurali"]),
        ("Ali'nin topu.", "Alinin topu.", ["yazim_kurali"]),
        ("Ali geldi.", "ali geldi.", ["yazim_kurali"]),
        ("Su ver.", "Suver.", ["bitisik_ayri"]),
        ("Kitaplar var.", "Kit aplar var.", ["bitisik_ayri"]),
        ("Kedi geldi.", "Kedi geldi", ["noktalama"]),
        ("Kedi geldi.", "Kedi gelri.", ["diger_degistirme"]),
    ],
)
def test_classification(ref, hyp, expected):
    assert types(ref, hyp) == expected


def test_extra_spaces_are_ignored():
    assert types("Kedi geldi.", "  Kedi   geldi. ") == []


def test_correct_ops_rebuild_written():
    ref, hyp = "Ayşe'nin kedisi ağaca tırmandı.", "ayşenin kedsi aağaca tırmnadı"
    ops = align(ref, hyp)
    assert "".join(op["hyp"] for op in ops) == hyp


def test_features_shape():
    feats, errors = extract_features("Dedem bahçede domates topladı.", "Bedem bahçde domates topladı.")
    assert list(feats) == FEATURE_NAMES
    assert len(errors) == 2
    assert 0 < feats["hatali_sozcuk_orani"] <= 1


@pytest.mark.skipif(not (ROOT / "data/generated/val.jsonl").exists(), reason="önce veri üretin")
def test_extraction_agrees_with_generator_log():
    """Tür bazında sayım uyumu: hizalama üretecin eklediği hataların büyük kısmını bulmalı."""
    rows = [json.loads(l) for l in open(ROOT / "data/generated/val.jsonl", encoding="utf-8")][:100]
    tp = pred = true = 0
    for r in rows:
        t = Counter(e["type"] for e in r["errors"])
        p = Counter(e["type"] for e in extract_errors(r["reference"], r["written"]) if e["type"] != "noktalama")
        tp += sum((t & p).values())
        pred += sum(p.values())
        true += sum(t.values())
    assert tp / true > 0.85 and tp / pred > 0.85
