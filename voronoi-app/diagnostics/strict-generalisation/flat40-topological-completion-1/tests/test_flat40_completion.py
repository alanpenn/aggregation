"""Flat 40 topological completion tests.

Run: .venv/bin/python -m pytest diagnostics/strict-generalisation/flat40-topological-completion-1/tests -q
"""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"))
os.chdir(ROOT)

import pytest

import canonical_core_restored as core
import certifier

OUT = Path(ROOT) / "diagnostics/strict-generalisation/flat40-topological-completion-1"
MS = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
REF28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991, 1064,
         1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]


@pytest.fixture(scope="module")
def P():
    return core.canonical_flat40_problem()


@pytest.fixture(scope="module")
def fps(P):
    return {"settlement_fp": core.settlement_fingerprint(P), "candidate_fp": core.candidate_pool_fingerprint(P)}


def test_baseline_28_reproduces_and_certifies(P, fps):
    cert = certifier.evaluate(P, REF28, **fps)
    assert cert["feasible"] and cert["verdicts"] == {k: True for k in ("F1", "F2", "F3", "F4", "F5")}
    assert cert["measured_winding_rank"] == 24


def test_baseline_topology_recorded():
    b = json.loads((OUT / "baseline-topology.json").read_text())
    assert b["topology"]["md_doorway_pairs"] == 4950
    assert abs(b["topology"]["md_doorway"] - 1.069697) < 1e-5
    assert b["topology"]["doorway_pair_distribution"]


def test_optimised_is_28_and_feasible_and_replays(P, fps):
    opt = json.loads((OUT / "optimised-selection.json").read_text())
    sel = opt["selection"]
    assert len(sel) == 28 and len(set(sel)) == 28
    cert = certifier.evaluate(P, sel, **fps)
    assert cert["feasible"] and cert["measured_winding_rank"] == 24
    base = json.loads((OUT / "baseline-topology.json").read_text())
    assert cert["fingerprints"]["exact_convex_region_set"] == base["certificate"]["fingerprints"]["exact_convex_region_set"]
    oc = json.loads((OUT / "optimised-certificate.json").read_text())
    assert oc["replay_ok"] is True


def test_improvement_non_negative():
    imp = json.loads((OUT / "improvement.json").read_text())
    assert imp["md_doorway_after"] <= imp["md_doorway_before"] + 1e-12
    assert imp["improvement_pct"] >= 0


def test_derived_dataset_fills_only_flat40():
    prov = json.loads((OUT / "flat40-completion-provenance.json").read_text())
    assert prov["other_29_unchanged"] is True
    rows = list(csv.DictReader(open(OUT / "canonical-30-completed-topology.csv")))
    assert len(rows) == 30
    flat = [r for r in rows if r["terrain"] == "flat" and r["seed"] == "40"][0]
    assert flat["topology_status"].startswith("post-hoc-completed")
    assert float(flat["md_after"]) > 0


def test_original_master_csv_untouched():
    # the frozen original must still have empty flat-40 depths
    rows = list(csv.DictReader(open(MS / "master-results.csv")))
    flat = [r for r in rows if r["terrain"] == "flat" and r["seed"] == "40"][0]
    assert flat["md_after"] in ("", "None")
