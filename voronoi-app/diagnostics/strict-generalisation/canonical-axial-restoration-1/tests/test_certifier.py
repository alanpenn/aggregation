"""Regression tests for the single authoritative F1-F5 certification interface.

Run:  .venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-axial-restoration-1/tests -q
"""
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

REF28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991, 1064,
         1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]


@pytest.fixture(scope="module")
def P():
    return core.canonical_flat40_problem()


@pytest.fixture(scope="module")
def fps(P):
    return {"settlement_fp": core.settlement_fingerprint(P),
            "candidate_fp": core.candidate_pool_fingerprint(P)}


def test_flat40_28_passes_all_f1_f5(P, fps):
    cert = certifier.evaluate(P, REF28, **fps)
    assert cert["feasible"] is True
    assert cert["verdicts"] == {"F1": True, "F2": True, "F3": True, "F4": True, "F5": True}
    assert cert["measured_winding_rank"] == cert["required_winding_rank"] == 24
    assert cert["regions_covered"] == cert["regions_total"] == 596
    assert cert["doorways_served"] == cert["doorways_total"] == 100
    assert cert["fingerprints"]["exact_convex_region_set"] == core.region_set_fingerprint(P)


def test_legacy_reader_still_works():
    # Historical certificate inventory must remain readable and unchanged in shape.
    hist = json.loads(Path(ROOT, "diagnostics/strict-generalisation/axial-28-solution-landscape-1/inventory.json").read_text())
    assert sorted(hist["maps"]["28"]) == REF28
    assert hist["region_count_596"] == 596
    assert hist["candidate_pool_sha256"].startswith("78eb65a158a7c72f")


def test_f2_only_failure_blocks_certificate(P, fps):
    """A map satisfying F1,F3,F4,F5 but failing F2 must NOT obtain a full canonical certificate.

    The F2-only fixture is the controlled synthetic doorway-incidence population: one fake
    doorway attached to NO candidate. Coverage/connectivity/rank/clearance are untouched.
    """
    saved = list(P.cand_doors)
    P.cand_doors = [set(s) for s in saved] + [set()]   # phantom door served by nobody
    P.doors = list(P.doors) + [{"open_cell": -1, "building_cell": -1, "point": ["0", "0"]}]
    try:
        cert = certifier.evaluate(P, REF28, **fps)
    finally:
        P.cand_doors = saved
        P.doors = P.doors[:-1]
    assert cert["verdicts"] == {"F1": True, "F2": False, "F3": True, "F4": True, "F5": True}
    assert cert["feasible"] is False
    # and the original map still certifies cleanly afterwards
    assert certifier.evaluate(P, REF28, **fps)["feasible"] is True


def test_historical_legacy_certify_omits_f2(P, fps):
    """The legacy canonical_core.certify (F1,F3,F4,F5) says feasible on the phantom-door
    problem where the full certificate rejects it -- demonstrating the closed gap."""
    saved_doors = list(P.doors)
    saved_cd = list(P.cand_doors)
    P.cand_doors = [set(s) for s in saved_cd] + [set()]
    P.doors = saved_doors + [{"open_cell": -1, "building_cell": -1, "point": ["0", "0"]}]
    try:
        legacy_ok, _ = core.legacy_certify(P, REF28)
        full = certifier.evaluate(P, REF28, **fps)
    finally:
        P.doors = saved_doors
        P.cand_doors = saved_cd
    assert legacy_ok is True
    assert full["feasible"] is False and full["verdicts"]["F2"] is False


def test_f1_failure_detected(P, fps):
    cert = certifier.evaluate(P, REF28[:20], **fps)
    assert cert["verdicts"]["F1"] is False
    assert cert["feasible"] is False


def test_f3_disconnection_detected(P, fps):
    """Controlled fixture: find two pool lines that do not intersect; selecting both (plus
    any coverage-optional singles) yields >1 segment component => F3 fails while the other
    constraints are evaluated independently."""
    from voronoi_app.exact_axial import _segment_graph
    import networkx as nx
    # a non-intersecting pair from the frozen pool guarantees two components
    g = P.graph
    pair = None
    for a in range(len(P.lines)):
        for b in range(a + 1, len(P.lines)):
            if not g.has_edge(a, b):
                pair = [a, b]
                break
        if pair:
            break
    cert = certifier.evaluate(P, pair, **fps)
    assert cert["verdicts"]["F3"] is False
    assert cert["segment_components"] > 1
    assert cert["feasible"] is False


def test_f4_insufficient_rank_detected(P, fps):
    greedy = core.coverage_only_greedy(P)
    cert = certifier.evaluate(P, greedy, **fps)
    assert cert["verdicts"]["F4"] is False
    assert cert["measured_winding_rank"] < cert["required_winding_rank"]


def test_f5_penetration_detected(P, fps):
    """Systematically find a candidate (or synthetic segment) that penetrates a building
    interior and confirm the certificate flags F5."""
    found = None
    for i, line in enumerate(P.lines):
        if not P.clear.permits_exact(line.start, line.end):
            found = i
            break
    if found is None:
        # No pool line penetrates by construction (F5 always holds on the frozen pool).
        # Use a controlled fixture: inject a synthetic penetrating line.
        from voronoi_app.exact_axial import ExactCandidate
        occ = next(iter(P.occupied.values()))
        ring = list(occ.exterior.coords)
        a, b = ring[0], ring[len(ring) // 2]
        from voronoi_app.angular import _exact_point
        sa, sb = _exact_point(a), _exact_point(b)
        P.lines = list(P.lines) + [ExactCandidate(len(P.lines), sa, sb, sa, sb, "fixture")]
        P.cand_regions = list(P.cand_regions) + [set()]
        P.cand_doors = list(P.cand_doors) + [set()]
        found = len(P.lines) - 1
        try:
            cert = certifier.evaluate(P, REF28 + [found], **fps)
        finally:
            P.lines = P.lines[:-1]; P.cand_regions = P.cand_regions[:-1]; P.cand_doors = P.cand_doors[:-1]
    else:
        cert = certifier.evaluate(P, REF28 + [found], **fps)
    assert cert["verdicts"]["F5"] is False
    assert cert["feasible"] is False
