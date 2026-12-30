import random
from pathlib import Path

import pytest
import yaml

from harf_izi.error_ops import ERROR_TYPES, RISK_TYPES
from harf_izi.generator import apply_errors, corrupt, sample_child, validate_config

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "profiles.yaml"
TEXT = (
    "Dedem bahçede domates topladı. Ben de ona yardım ettim. "
    "Ayşe'nin kedisi ağacın dalına tırmandı. Bu kitabı sen mi okudun?"
)


@pytest.fixture
def cfg():
    with open(CONFIG, encoding="utf-8") as f:
        c = yaml.safe_load(f)
    validate_config(c)
    return c


def test_reconstruction_from_error_log(cfg):
    rng = random.Random(1)
    for _ in range(300):
        child = sample_child(cfg, rng.choice([2, 3, 4]), rng.choice(["tipik", "riskli"]), rng)
        # Hatalar sık olsun diye oranları büyüt.
        rates = {t: min(r * 10, 0.5) for t, r in child.rates.items()}
        written, errors = corrupt(TEXT, rates, rng)
        assert apply_errors(TEXT, errors) == written
        assert all(e["type"] in ERROR_TYPES for e in errors)
        assert all(TEXT[e["pos"] : e["pos"] + len(e["ref"])] == e["ref"] for e in errors)


def test_zero_rates_leave_text_unchanged():
    written, errors = corrupt(TEXT, {t: 0.0 for t in ERROR_TYPES}, random.Random(0))
    assert written == TEXT and errors == []


def test_deterministic_with_seed(cfg):
    def run():
        rng = random.Random(7)
        child = sample_child(cfg, 3, "riskli", rng)
        return corrupt(TEXT, child.rates, rng)

    assert run() == run()


def test_risky_children_make_more_risk_errors(cfg):
    rng = random.Random(3)

    def mean_risk_errors(label):
        total = 0
        for _ in range(400):
            child = sample_child(cfg, 3, label, rng)
            _, errors = corrupt(TEXT, child.rates, rng)
            total += sum(e["type"] in RISK_TYPES for e in errors)
        return total / 400

    assert mean_risk_errors("riskli") > 2 * mean_risk_errors("tipik")


def test_grade_multiplier_skips_flat_types(cfg):
    cfg["child_variability_sigma"] = 0.0
    cfg["confounders"] = {}
    g2 = sample_child(cfg, 2, "tipik", random.Random(0))
    g4 = sample_child(cfg, 4, "tipik", random.Random(0))
    assert g2.rates["yazim_kurali"] == pytest.approx(g4.rates["yazim_kurali"])
    assert g2.rates["harf_atlama"] > g4.rates["harf_atlama"]


def test_full_overlap_removes_risk_multipliers(cfg):
    cfg["overlap"] = 1.0
    cfg["child_variability_sigma"] = 0.0
    cfg["confounders"] = {}
    tipik = sample_child(cfg, 3, "tipik", random.Random(0))
    riskli = sample_child(cfg, 3, "riskli", random.Random(0))
    assert riskli.rates == pytest.approx(tipik.rates)
