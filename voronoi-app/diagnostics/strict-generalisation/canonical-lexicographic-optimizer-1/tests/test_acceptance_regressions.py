"""Hill 40 and Flat 40 acceptance regressions as pytest checks.

The full optimiser runs are stored in regressions/hill40-regression.json and
regressions/flat40-regression.json (produced by scripts/run_acceptance_regressions.py). These
tests assert the regression facts and re-certify the saved final selections from the real
canonical problems (cheap: two certifier calls each).
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"
sys.path.insert(0, ROOT)
sys.path.insert(0, str(REST))

import pytest

import canonical_core_restored as core
import certifier

REG = Path(ROOT) / "diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/regressions"
HILL_COVER = (REST.parent / "work/hill40-cover/"
              "a30e073331c3b3d636d325e22ee1fec0b15858c0b67b5e90fc27629e011a44b2/cover.json")


@pytest.fixture(scope="module")
def hill_prob():
    P = core.canonical_hill40_problem(str(HILL_COVER))
    fps = {"settlement_fp": core.settlement_fingerprint(P),
           "candidate_fp": core.candidate_pool_fingerprint(P)}
    return P, fps


@pytest.fixture(scope="module")
def flat_prob():
    P = core.canonical_flat40_problem()
    fps = {"settlement_fp": core.settlement_fingerprint(P),
           "candidate_fp": core.candidate_pool_fingerprint(P)}
    return P, fps


def test_hill40_regression_result(hill_prob):
    P, fps = hill_prob
    r = json.load(open(REG / "hill40-regression.json"))
    assert r["problem"]["regions"] == 592
    assert r["problem"]["candidates"] == 1492
    assert r["problem"]["required_rank"] == 17
    assert r["final"]["cardinality"] <= 28, "optimiser regression: >28 lines on Hill 40"
    c = certifier.evaluate(P, r["final"]["selection"], **fps)
    assert c["feasible"] and c["measured_winding_rank"] == 17


def test_hill40_deletable_lines(hill_prob):
    P, fps = hill_prob
    r = json.load(open(REG / "hill40-regression.json"))
    for i in ("1400", "1417", "1439", "1486"):
        assert r["deletable_1400_1417_1439_1486"][i] is True


def test_flat40_regression_result(flat_prob):
    P, fps = flat_prob
    r = json.load(open(REG / "flat40-regression.json"))
    assert r["problem"]["regions"] == 596
    assert r["problem"]["candidates"] == 1534
    assert r["problem"]["required_rank"] == 24
    assert r["start"]["cardinality"] == 28
    assert abs(r["start"]["md_doorway"] - 1.0236363636) < 1e-6
    c = certifier.evaluate(P, r["final"]["selection"], **fps)
    assert c["feasible"] and c["measured_winding_rank"] == 24
    assert r["final"]["cardinality"] <= 28
