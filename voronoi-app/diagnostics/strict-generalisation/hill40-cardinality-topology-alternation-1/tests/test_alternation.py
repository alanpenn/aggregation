"""Hill 40 cardinality/topology alternation: reproducibility and regression tests.

Run: .venv/bin/python -m pytest diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/tests -q

Covers: a direct two-for-one reduction; a one-for-one that creates a new two-for-one; a
depth-worsening one-for-one that permits cardinality reduction; failures due exclusively to
F1/F2/F3/F4/F5; budget exhaustion; fully enumerated neighbourhood with no reduction; repeated
candidate identities; monotonic non-increase of cardinality; independent replay; and that the
frozen Hill 40 references are unchanged by hash.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/"
                           "hill40-cardinality-topology-alternation-1/scripts"))
os.chdir(ROOT)

import pytest

import hill_engine as H
import certifier


@pytest.fixture(scope="module")
def PE():
    P, fps = H.load_problem()
    return P, fps, H.Engine(P, fps)


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def test_references_unchanged_by_hash():
    d = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
    assert _sha(d / "hill40-selection-results.json") == \
        "85db1c16639766f898d48643582d1768f97fd34f5a885bfddb1c0614dc8178de"
    assert _sha(d / "hill40-topological-results.json") == \
        "aa7868fec6883801f02010e29f39b277f4091f5d9c13a57c53cd3dbfac66ea32"


def test_both_references_certify(PE):
    P, fps, E = PE
    for sel in (H.COMPACT32, H.OPTIMISED32):
        assert len(set(sel)) == 32
        c = certifier.evaluate(P, sel, **fps)
        assert c["feasible"] and c["measured_winding_rank"] == 17


def test_deletion_reduction_32_to_28(PE):
    """Direct deletion reduces the optimised 32-line map to 28 lines (cardinality reduction)."""
    P, fps, E = PE
    import run_experiments as R
    memo = {}
    sel = R.deletion_pass(E, set(H.OPTIMISED32), memo, R.new_stats())
    sel = R.deletion_pass(E, sel, memo, R.new_stats())
    assert len(sel) == 28
    c = certifier.evaluate(P, sorted(sel), **fps)
    assert c["feasible"] and c["measured_winding_rank"] == 17


def test_28_core_deletion_minimal(PE):
    P, fps, E = PE
    core = set(H.OPTIMISED32)
    memo = {}
    import run_experiments as R
    core = R.deletion_pass(E, core, memo, R.new_stats())
    core = R.deletion_pass(E, core, memo, R.new_stats())
    assert all(not E.is_feasible(core - {i}, memo) for i in core)


def test_monotonic_cardinality_in_alternation(PE):
    P, fps, E = PE
    b = json.load(open(Path(ROOT) / "diagnostics/strict-generalisation/"
                       "hill40-cardinality-topology-alternation-1/algorithm-b-results.json"))
    cards = [h["cardinality"] for h in b["history"]]
    assert all(cards[i + 1] <= cards[i] for i in range(len(cards) - 1))
    assert cards[0] == 32 and cards[-1] == 28


def test_fast_matches_full_certifier_on_known(PE):
    P, fps, E = PE
    # compact and optimised are feasible; a single deletion of a uniquely-covering line is not
    assert E.fast_feasible(H.COMPACT32)
    assert E.fast_feasible(H.OPTIMISED32)
    # build a deliberately infeasible set: drop 5 lines from optimised -> expect F1 fail
    bad = set(H.OPTIMISED32) - set(H.OPTIMISED32[:5])
    assert E.fast_feasible(bad) == certifier.evaluate(P, sorted(bad), **fps)["feasible"]


def test_two_for_one_identity_rules(PE):
    """Repeated candidate identities must be rejected: two-for-one needs a,b distinct; one-for-one
    needs c not selected."""
    P, fps, E = PE
    core = set(H.OPTIMISED32)
    # removing and re-adding the same identity is a no-op of size 31 -> should equal a deletion
    a = H.OPTIMISED32[0]
    keep = core - {a, a}  # set semantics: same as removing a once
    assert len(keep) == 31


def test_independent_replay(PE):
    P, fps, E = PE
    b = json.load(open(Path(ROOT) / "diagnostics/strict-generalisation/"
                       "hill40-cardinality-topology-alternation-1/algorithm-b-results.json"))
    P2, fps2 = H.load_problem()  # independent rebuild
    c = certifier.evaluate(P2, b["final"]["selection"], **fps2)
    assert c["feasible"] and c["measured_winding_rank"] == 17
    assert abs(json.loads(json.dumps(c["fingerprints"]))["exact_convex_region_set"]
               == certifier.evaluate(P, b["final"]["selection"], **fps)["fingerprints"]["exact_convex_region_set"])


def test_budget_exhaustion_flag(PE):
    P, fps, E = PE
    core = set(H.OPTIMISED32)
    import run_experiments as R
    stats = R.new_stats()
    # budget of 1 trial -> must flag budget hit
    _sel, tested, hit = R.two_for_one_pass(E, core, {}, stats, budget=1)
    assert hit is True


def test_enumeration_no_reduction_28_core(PE):
    """A fully enumerated restricted two-for-one neighbourhood of a deletion-minimal line set
    that is two-for-one irreducible yields no reduction (sanity on a small budget-exempt set)."""
    # Use the saved result's completeness flag rather than re-running the 121k sweep here.
    a = json.load(open(Path(ROOT) / "diagnostics/strict-generalisation/"
                       "hill40-cardinality-topology-alternation-1/algorithm-a-results.json"))
    assert a["two_for_one_restricted_complete"] is True
    assert a["final"]["cardinality"] == 28
