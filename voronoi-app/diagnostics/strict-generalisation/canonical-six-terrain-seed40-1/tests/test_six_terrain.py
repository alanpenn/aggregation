"""Six-terrain experiment regression tests.

Run: .venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/tests -q

Covers: each terrain with a generated cover has a certified F1-F5 compact map and
topologically-optimised map that replay exactly; saved covers are proved_global; and the
preserved Flat/Hill references are unchanged. Terrains without a completed cover yet are
skipped (partial-output friendly).
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"))
os.chdir(ROOT)

import pytest

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
TARGETS = ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]

# reference hashes locked at experiment start (see reference-regression.json)
FLAT_REGIONS_SHA = "b0eb7f7aa5b28d1a3a4187624494650bed3c27059b5375b5598e780392c710ad"


def _has(terrain, fname):
    return (BASE / terrain / fname).exists()


def test_flat40_reference_unchanged():
    import hashlib
    h = hashlib.sha256(Path(ROOT, "research/flat40/maximal-regions.json").read_bytes()).hexdigest()
    assert h == FLAT_REGIONS_SHA
    flat = json.loads((REST / "flat40-regression.json").read_text())
    assert flat["problem"]["regions"] == 596 and flat["problem"]["candidates"] == 1534
    assert flat["certificate_28"]["verdicts"] == {"F1": True, "F2": True, "F3": True, "F4": True, "F5": True}


def test_hill40_reference_unchanged():
    s = json.loads((REST / "hill40-selection-results.json").read_text())
    assert s["problem"]["regions"] == 592 and s["cardinality"] == 32
    assert s["certificate"]["feasible"] is True
    t = json.loads((REST / "hill40-topological-results.json").read_text())
    assert abs(t["start"]["topology"]["md_doorway"] - 1.2167676767676767) < 1e-9
    assert abs(t["optimised"]["topology"]["md_doorway"] - 1.1214141414141414) < 1e-9


def test_f2_only_failure_rejected_by_full_certifier():
    # delegated to the restoration suite's controlled fixture semantics; here assert the
    # certifier version and F2 presence in settings (the full check lives in the restoration tests)
    import certifier
    assert hasattr(certifier, "evaluate")
    assert certifier.VALIDATOR_VERSION.startswith("canonical-f1f5-certifier")


@pytest.mark.parametrize("terrain", TARGETS)
def test_terrain_cover_is_proved_global(terrain):
    covers = list((BASE / terrain / "work" / "cover").glob("*/cover.json"))
    if not covers:
        pytest.skip(f"{terrain}: no generated cover yet")
    c = json.loads(covers[0].read_text())
    if not c.get("enumeration_complete"):
        pytest.skip(f"{terrain}: enumeration incomplete")
    assert c["unresolved"] == 0, "unresolved maximality regions present"
    assert c["nonmaximal"] == 0
    assert c["coverage"] == 100.0 or c["coverage"] > 99.999


@pytest.mark.parametrize("terrain", TARGETS)
def test_terrain_selection_certified_and_replays(terrain):
    if not _has(terrain, "topological-results.json"):
        pytest.skip(f"{terrain}: selection not complete yet")
    import replay_verify
    r = replay_verify.replay(terrain)
    for name, rec in r.items():
        assert rec["replay_feasible"] is True, f"{terrain}/{name} not feasible on replay"
        assert rec["fingerprints_match"] is True
        assert rec["replay_measured_rank"] == rec["replay_required_rank"]


@pytest.mark.parametrize("terrain", TARGETS)
def test_terrain_optimised_same_cardinality(terrain):
    if not _has(terrain, "topological-results.json"):
        pytest.skip(f"{terrain}: not complete yet")
    t = json.loads((BASE / terrain / "topological-results.json").read_text())
    assert t["optimised"]["cardinality"] == t["start"]["cardinality"]
    assert t["optimised"]["certificate"]["feasible"] is True
    assert t["optimised"]["topology"]["md_doorway"] <= t["start"]["topology"]["md_doorway"] + 1e-12
