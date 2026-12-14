"""Multi-seed study regression tests.

Run: .venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-multiseed-30-1/tests -q

Verifies: frozen seed-40 references unchanged; the generator reproduces archived seed-42
inputs; and every completed new case has a full F1-F5-certified compact + optimised map that
replays exactly. Cases not yet complete are skipped (partial-friendly).
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1/scripts"))
os.chdir(ROOT)

import pytest

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
S40 = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 42, 101, 202]


def test_frozen_seed40_references_unchanged():
    syn = json.loads((S40 / "synthesis.json").read_text())
    assert syn["flat-40"]["regions"] == 596 and syn["flat-40"]["compact_lines"] == 28
    assert syn["hill-40"]["regions"] == 592 and syn["hill-40"]["compact_lines"] == 32
    assert abs(syn["hill-40"]["md_after"] - 1.1214141414141414) < 1e-9


def test_generator_reproduction_compatibility():
    p = BASE / "reproduction-compatibility.json"
    if not p.exists():
        pytest.skip("no reproduction check yet")
    d = json.loads(p.read_text())
    for k, v in d["results"].items():
        assert v["settlement_identical"] and v["topology_identical"] and v["candidate_pool_fingerprint_identical"]


@pytest.mark.parametrize("case", [f"{t}-{s}" for s in SEEDS for t in TERRAINS])
def test_case_certified_and_replays(case):
    d = BASE / case
    if not (d / "topological-results.json").exists():
        pytest.skip(f"{case}: not complete")
    sel = json.loads((d / "selection-results.json").read_text())
    top = json.loads((d / "topological-results.json").read_text())
    assert sel["certificate"]["feasible"] is True, f"{case} compact not feasible"
    assert sel["certificate"]["verdicts"] == {"F1": True, "F2": True, "F3": True, "F4": True, "F5": True}
    assert top["optimised"]["certificate"]["feasible"] is True, f"{case} optimised not feasible"
    assert top["optimised"]["cardinality"] == sel["cardinality"], f"{case} cardinality changed in stage B"
    assert top["optimised"]["topology"]["md_doorway"] <= top["start"]["topology"]["md_doorway"] + 1e-12
    rv = d / "replay-verification.json"
    if rv.exists():
        r = json.loads(rv.read_text())
        for name, rec in r.items():
            assert rec["replay_feasible"] is True and rec["fingerprints_match"] is True
