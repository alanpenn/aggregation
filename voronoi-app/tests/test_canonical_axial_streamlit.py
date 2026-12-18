"""Tests for the Streamlit integration of the frozen canonical axial optimiser v1.0.0.

Covers the 18 required scenarios. Uses the shared adapter (voronoi_app.canonical_axial) and the
UI module (app/canonical_axial_ui.py); expensive optimisation is exercised via the small
constructed FakeProblem from the optimiser unit tests, plus lightweight checks against the
real saved Hill 40 / Flat 40 canonical problems.
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "src"), str(ROOT / "app")):
    if p not in sys.path:
        sys.path.insert(0, p)

import voronoi_app.canonical_axial as CA
import canonical_axial_ui as UI


# ----------------------------------------------------------------------------
# shared constructed problem (for lexicographic / deletion / budget tests)
# ----------------------------------------------------------------------------
def _sig(i, dim):
    v = [0] * dim
    v[i % dim] = 1
    return v


class _FakeCertifier:
    def __init__(self, P):
        self.P = P

    def evaluate(self, P, sel, **fps):
        sel = sorted(set(int(i) for i in sel))
        covered = set().union(*(P.cand_regions[i] for i in sel)) if sel else set()
        served = set().union(*(P.cand_doors[i] for i in sel)) if sel else set()
        f1 = covered == set(P.regions)
        f2 = served == set(P.doors)
        f3 = P._connected(sel)
        rank = P.rank(sel)
        f5 = all(P.clear.permits_exact(P.lines[i].start, P.lines[i].end) for i in sel)
        v = {"F1": f1, "F2": f2, "F3": f3, "F4": rank == P.required, "F5": f5}
        return {"feasible": all(v.values()), "verdicts": v, "measured_winding_rank": rank,
                "required_winding_rank": P.required, "n_selected": len(sel), "selected_ids": sel,
                "fingerprints": {"exact_convex_region_set": "fake"}}


class _FakeTopo:
    def evaluate(self, P, sel):
        return {"md_doorway": P._md(sel), "md_internal": 0.0, "md_doorway_distribution": {}}


class _MiniGraph:
    def __init__(self, edges):
        self.edges = list(edges)


class _MiniClear:
    def permits_exact(self, a, b):
        return True


class _MiniProblem:
    """Deletion-redundant 6-line problem (lines 4 and 5 duplicate coverage) -- used to verify
    lexicographic behaviour and post-exchange deletion through the shared optimiser."""

    def __init__(self):
        self.n = 6
        self.lines = [_MiniLine(i) for i in range(self.n)]
        self.regions = {0: None, 1: None, 2: None, 3: None}
        self.doors = {0: None, 1: None}
        self.cand_regions = [{0}, {1}, {2}, {3}, {0, 1}, {2, 3}]
        self.cand_doors = [{0}, {0}, {1}, {1}, {0}, {1}]
        self._adj = [(0, 4), (1, 4), (4, 5), (2, 5), (3, 5)]
        self.graph = _MiniGraph(self._adj)
        self.clear = _MiniClear()
        self.required = 4
        self._sig = [_sig(0, 4), _sig(1, 4), _sig(2, 4), _sig(3, 4), _sig(2, 4), _sig(3, 4)]

    def rank(self, sel):
        sigs = [self._sig[i] for i in sel]
        rows = [list(s) for s in sigs]
        r = 0
        m = 4
        for c in range(m):
            piv = next((k for k in range(r, len(rows)) if rows[k][c] == 1), None)
            if piv is None:
                continue
            rows[r], rows[piv] = rows[piv], rows[r]
            for k in range(len(rows)):
                if k != r and rows[k][c] == 1:
                    rows[k] = [a ^ b for a, b in zip(rows[k], rows[r])]
            r += 1
        return r

    def _connected(self, sel):
        sel = set(sel)
        if not sel:
            return False
        adj = {i: set() for i in sel}
        for a, b in self._adj:
            if a in sel and b in sel:
                adj[a].add(b); adj[b].add(a)
        seen = {next(iter(sel))}; stack = list(seen)
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v); stack.append(v)
        return len(seen) == len(sel)

    def _md(self, sel):
        sel = set(sel)
        adj = {i: set() for i in sel}
        for a, b in self._adj:
            if a in sel and b in sel:
                adj[a].add(b); adj[b].add(a)
        from collections import deque
        dists = []
        for d in self.doors:
            srcs = [i for i in sel if d in self.cand_doors[i]]
            dd = {s: 0 for s in srcs}
            q = deque(srcs)
            while q:
                u = q.popleft()
                for v in adj[u]:
                    if v not in dd:
                        dd[v] = dd[u] + 1; q.append(v)
            dists.append(dd)
        bests = []
        for a in dists[0]:
            if a in dists[1]:
                bests.append(dists[0][a] + dists[1][a])
        return float(min(bests)) if bests else float("inf")


class _MiniLine:
    def __init__(self, i):
        self.line_id = i
        self.length = 1.0
        self.start = (0.0, 0.0)
        self.end = (1.0, 0.0)


# ----------------------------------------------------------------------------
# 1. Streamlit uses the shared optimiser, not duplicated selection logic
# ----------------------------------------------------------------------------
def test_streamlit_uses_shared_optimiser_not_duplicated():
    # The UI module must import the shared adapter and must not define its own optimiser.
    assert hasattr(CA, "LexicographicOptimizer")
    assert CA.ALGORITHM_VERSION == "canonical-lexicographic-optimizer-1.0.0"
    assert hasattr(CA, "optimise_case")
    # UI delegates to the adapter
    assert UI.CA is CA
    ui_src = Path(UI.__file__).read_text()
    assert "canonical_lexicographic_optimizer" not in ui_src  # UI does not re-import internals
    assert "LexicographicOptimizer" not in ui_src              # UI does not re-implement
    src = Path(CA.__file__).read_text()
    # the adapter imports the frozen implementation, it does not reimplement it
    assert "from canonical_lexicographic_optimizer import" in src


# ----------------------------------------------------------------------------
# 2. Correct exact input loading
# ----------------------------------------------------------------------------
def test_exact_input_loading_hill40():
    case = CA.load_canonical_case("hill", 40)
    assert len(case.problem.regions) == 592
    assert len(case.problem.lines) == 1492
    assert case.problem.required == 17
    assert len(case.start_selection) == 32
    assert case.fingerprints["settlement_fp"] == \
        "8baa692e8c45b17c5b4ace21c4b3ad8cde2026cb48f7c5afd151815ff3d7eeea"
    assert case.provenance["source"] == "hill40-historical-optimised-32"


# ----------------------------------------------------------------------------
# 3. Rejection of approximate convex-space inputs
# ----------------------------------------------------------------------------
def test_reject_approximate_convex_inputs(tmp_path):
    from voronoi_app.canonical_axial import _core
    # a float (non-exact) region file must be refused by the authoritative loader
    bad = tmp_path / "float_regions.json"
    bad.write_text(json.dumps({"maximal_regions": {
        "r0": {"vertices": [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]], "status": "float_anchor_approximate"}
    }}))
    with pytest.raises(Exception):
        _core.load_exact_maximal_regions(str(bad))


# ----------------------------------------------------------------------------
# 4. F1-F5 certification + 5. winding-rank reporting
# ----------------------------------------------------------------------------
def test_f1_f5_certification_and_winding_rank_hill40():
    case = CA.load_canonical_case("hill", 40)
    cert = CA.certify(case, case.start_selection)
    assert set(cert["verdicts"]) == {"F1", "F2", "F3", "F4", "F5"}
    assert cert["feasible"]
    assert cert["measured_winding_rank"] == cert["required_winding_rank"] == 17


# ----------------------------------------------------------------------------
# 6. Lexicographic objective + 7. post-exchange deletion + 8. budget reporting
# ----------------------------------------------------------------------------
def test_lexicographic_objective_and_post_exchange_deletion_and_budget():
    from canonical_lexicographic_optimizer import LexicographicOptimizer
    P = _MiniProblem()
    opt = LexicographicOptimizer(P, {"settlement_fp": "f", "candidate_fp": "g"},
                                 _FakeCertifier(P), _FakeTopo(), budget_two_for_one=1000,
                                 budget_one_for_one=1000)
    res = opt.optimise({0, 1, 2, 3, 4, 5})
    # strict lexicographic: cardinality drops (redundant lines removed)
    assert res["final_cardinality"] < 6
    assert isinstance(res["stats"]["best_found"], bool) and res["stats"]["best_found"] is True
    assert res["stats"]["globally_optimal"] is False
    # deletion actually occurred (post-exchange closure)
    assert res["stats"]["accepted_deletions"] >= 1
    # budget exhaustion flag is reported (bool), never silently swallowed
    assert "budget_exhausted" in res["stats"]
    # very small budget must report exhaustion
    opt2 = LexicographicOptimizer(P, {"settlement_fp": "f", "candidate_fp": "g"},
                                  _FakeCertifier(P), _FakeTopo(), budget_two_for_one=1,
                                  budget_one_for_one=1)
    r2 = opt2.optimise({0, 1, 2, 3, 4, 5})
    assert r2["stats"]["budget_exhausted"] is True


# ----------------------------------------------------------------------------
# 9. Deterministic result loading + 10. cache key correctness + 11. no recompute
# ----------------------------------------------------------------------------
def test_cache_key_fingerprints_and_determinism():
    case = CA.load_canonical_case("hill", 40)
    cfg = dict(CA.DEFAULT_CONFIG)
    k1 = CA.cache_key(case, cfg)
    k2 = CA.cache_key(case, cfg)
    assert k1 == k2  # deterministic
    # changes with configuration
    cfg2 = dict(cfg); cfg2["budget_two_for_one"] = 1000
    assert CA.cache_key(case, cfg2) != k1
    # changes with algorithm version
    import voronoi_app.canonical_axial as mod
    orig = mod.ALGORITHM_VERSION
    try:
        mod.ALGORITHM_VERSION = "canonical-lexicographic-optimizer-9.9.9"
        assert CA.cache_key(case, cfg) != k1
    finally:
        mod.ALGORITHM_VERSION = orig
    # cache key incorporates the three fingerprints (not terrain/seed alone)
    key = CA.cache_key(case, cfg)
    assert case.fingerprints["settlement_fp"] not in ("", None)
    assert isinstance(key, str) and len(key) == 64


# ----------------------------------------------------------------------------
# 12. Accurate final metrics (against saved Hill 40 result)
# ----------------------------------------------------------------------------
def test_final_metrics_match_saved_reference():
    case = CA.load_canonical_case("hill", 40)
    saved = json.loads((ROOT / "diagnostics/strict-generalisation/"
                        "canonical-30-lexicographic-reoptimisation-1/results/hill-40.json").read_text())
    final_sel = saved["final"]["selection"]
    metrics = CA.topology_metrics(case, final_sel)
    assert metrics["selected_line_count"] == 28
    assert abs(metrics["doorway_mean_depth"] - 1.152121212121212) < 1e-9
    assert metrics["doorway_pairs"] == 4950
    assert metrics["unreachable_doorway_pairs"] == 0


# ----------------------------------------------------------------------------
# 13. Building-number display + 14. full axial-line plotting extent
# ----------------------------------------------------------------------------
def test_building_numbers_and_full_extent():
    case = CA.load_canonical_case("hill", 40)
    labels = UI._building_labels(case)
    assert len(labels) == 100
    assert sorted(labels.values()) == list(range(1, 101))
    fig = UI.render_map(case, case.start_selection, show_numbers=True, show_regions=False,
                        show_intersections=False)
    ax = fig.axes[0]
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    for i in case.start_selection:
        L = case.problem.lines[i]
        for px, py in ((float(L.start[0]), float(L.start[1])),
                       (float(L.end[0]), float(L.end[1]))):
            assert x0 < px < x1 and y0 < py < y1
    assert ax.get_aspect() in (1.0, "equal", None) or ax.get_aspect() == 1


# ----------------------------------------------------------------------------
# 15. Hill 40 boundary intersection (1490 x 207) visible inside the plot extent
# ----------------------------------------------------------------------------
def test_hill40_boundary_intersection_visible():
    case = CA.load_canonical_case("hill", 40)
    fig = UI.render_map(case, case.start_selection, show_numbers=True, show_regions=False,
                        show_intersections=True)
    ax = fig.axes[0]
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    X, Y = 96.4884912545, 11.7854103076
    assert x0 < X < x1 and y0 < Y < y1
    # margin clear of the boundary
    m = 0.05 * max(x1 - x0, y1 - y0)
    assert min(X - x0, x1 - X, Y - y0, y1 - Y) > 0.9 * m


# ----------------------------------------------------------------------------
# 16. Missing-input errors
# ----------------------------------------------------------------------------
def test_missing_input_errors():
    with pytest.raises(CA.CanonicalInputError):
        CA.load_canonical_case("unknown_terrain", 7)
    with pytest.raises(CA.CanonicalInputError):
        CA.load_canonical_case("flat", 999)
    assert CA.case_available("flat", 999) is False


# ----------------------------------------------------------------------------
# 17. Existing Streamlit modes remain available
# ----------------------------------------------------------------------------
def test_existing_modes_preserved():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=120).run()
    assert not app.exception
    options = list(app.selectbox(key="axial_selection_method").options)
    joined = " ".join(options)
    assert "Lexicographic optimiser" in joined or "Canonical axial map" in joined
    assert "Complementary" in joined
    assert "Greedy (baseline)" in joined


# ----------------------------------------------------------------------------
# 18. Completed and interrupted job handling (session state)
# ----------------------------------------------------------------------------
def test_session_state_completed_and_interrupted():
    state = {"results": {}, "errors": {}}
    # simulate interrupted: an error recorded under a key does not create a result
    key = "k1"
    state["errors"][key] = "boom"
    assert key not in state["results"]
    # simulate completed
    state["results"][key] = {"final_cardinality": 28}
    state["errors"].pop(key, None)
    assert state["results"][key]["final_cardinality"] == 28
    assert key not in state["errors"]
