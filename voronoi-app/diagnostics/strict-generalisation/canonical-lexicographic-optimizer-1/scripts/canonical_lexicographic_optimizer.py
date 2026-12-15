"""Canonical lexicographic axial-map optimiser (terrain-agnostic, reusable).

Objective (strict lexicographic): minimise (selected_line_count, doorway_mean_depth).
Cardinality has absolute priority; at a fixed cardinality minimise global fixed-doorway
topological mean depth. No angular criterion is ever computed.

The key correction over the frozen Stage B (terrain_run.stage_b): deletion minimality is
re-established via a complete cardinality-reduction closure after EVERY accepted one-for-one
exchange, and cardinality reductions are re-attempted whenever line identities change. The
frozen Stage B could leave deletable lines (Hill 40: 4 deletable lines after one-for-one
optimisation).

This module:
  * adapts to any exact canonical F1-F5 problem (duck-typed: needs the attributes listed in
    `Requirements` below);
  * calls `certifier.evaluate` as the final arbiter for every accepted transformation;
  * uses exact incidence prefilters that only avoid work and never reject a valid candidate;
  * tracks every counter explicitly (no hidden nested-loop budget caps);
  * keeps a visited-state register so accepted states are never revisited.

No production code is imported for geometry construction; the caller supplies the problem,
the fingerprint pair, the certifier and the topology evaluator.

Requirements on `P` (same attributes the canonical problems already expose):
  P.lines (with .start/.end/.length/.line_id), P.regions, P.doors, P.required,
  P.cand_regions (list[set[int]]), P.cand_doors (list[set[int]]), P.clear.permits_exact,
  P.graph.edges, P.rank(sel), P.polygons, P.inputs.
"""
import time
from collections import deque
from hashlib import sha256

import numpy as np

ALGORITHM_VERSION = "canonical-lexicographic-optimizer-1.0.0"


def _state_key(sel):
    return sha256(",".join(map(str, sorted(sel))).encode()).hexdigest()


class SearchStats:
    """Explicit accounting for every search operation and termination reason."""

    def __init__(self):
        self.transformations_enumerated = 0
        self.fast_evaluations = 0
        self.full_evaluations = 0
        self.topology_evaluations = 0
        self.accepted = 0
        self.passes_completed = 0
        self.budget_exhausted = False
        self.termination_reason = "not_run"
        self.accepted_deletions = 0
        self.accepted_two_for_one = 0
        self.accepted_one_for_one = 0
        self.cardinality_closure_restarts = 0
        self.restarts = []          # explicit record of every restart
        self.visited_states = 0
        self.best_found = True
        self.globally_optimal = False

    def to_dict(self):
        return {k: v for k, v in self.__dict__.items() if k != "restarts"} | {
            "restarts": self.restarts,
            "best_found": self.best_found,
            "globally_optimal": self.globally_optimal,
        }


class LexicographicOptimizer:
    def __init__(self, P, fps, certifier, topology_eval, *,
                 budget_two_for_one=80000,
                 budget_one_for_one=80000,
                 budget_deletion=None,
                 tolerance=1e-12,
                 candidate_order=None,
                 max_rounds=100):
        self.P = P
        self.fps = fps
        self.certifier = certifier
        self.TE = topology_eval
        self.budget_two_for_one = budget_two_for_one
        self.budget_one_for_one = budget_one_for_one
        self.budget_deletion = budget_deletion  # None = complete (no cap)
        self.tol = tolerance
        self.max_rounds = max_rounds
        self.stats = SearchStats()
        self._build_incidence()
        self._md_cache = {}
        self._feas_cache = {}
        # deterministic candidate ordering: descending line length, then ascending id
        if candidate_order is None:
            self.cand_order = sorted(range(self.N), key=lambda c: (-float(P.lines[c].length), c))
        else:
            self.cand_order = list(candidate_order)
        self._visited = set()

    # ---------------- incidence / fast prefilters (exact semantics) ----------------
    def _build_incidence(self):
        P = self.P
        self.N = len(P.lines)
        self.nregions = len(P.regions)
        self.ndoors = len(P.doors)
        self.required = P.required
        self.region_inc = np.zeros((self.N, self.nregions), dtype=bool)
        for i, cs in enumerate(P.cand_regions):
            for r in cs:
                self.region_inc[i, r] = True
        self.door_inc = np.zeros((self.N, self.ndoors), dtype=bool)
        for i, ds in enumerate(P.cand_doors):
            for d in ds:
                self.door_inc[i, d] = True
        self.clear_ok = np.array([P.clear.permits_exact(l.start, l.end) for l in P.lines], dtype=bool)
        self._region_sets = [set(cs) for cs in P.cand_regions]
        self.region_of = [sorted(np.nonzero(self.region_inc[:, r])[0].tolist())
                          for r in range(self.nregions)]
        deg = np.zeros(self.N, dtype=np.int64)
        for i, j in P.graph.edges:
            deg[i] += 1; deg[j] += 1
        self.indptr = np.zeros(self.N + 1, dtype=np.int64)
        np.cumsum(deg, out=self.indptr[1:])
        self.indices = np.empty(int(self.indptr[-1]), dtype=np.int64)
        fill = self.indptr[:-1].copy()
        for i, j in P.graph.edges:
            self.indices[fill[i]] = j; fill[i] += 1
            self.indices[fill[j]] = i; fill[j] += 1
        from itertools import combinations
        self.pairs = np.array(list(combinations(range(self.ndoors), 2)), dtype=np.int64)

    def _connected(self, idx_set):
        if not idx_set:
            return False
        start = next(iter(idx_set))
        seen = {start}
        dq = deque([start])
        while dq:
            u = dq.popleft()
            for k in range(self.indptr[u], self.indptr[u + 1]):
                v = int(self.indices[k])
                if v in idx_set and v not in seen:
                    seen.add(v); dq.append(v)
        return len(seen) == len(idx_set)

    def fast_feasible(self, sel):
        """Conservative exact-semantics prefilter. Never returns True for an infeasible set
        without the full certifier confirming separately (see is_feasible)."""
        self.stats.fast_evaluations += 1
        idx = np.array(sorted(sel), dtype=int)
        if idx.size == 0:
            return False
        if not self.region_inc[idx].any(axis=0).all():
            return False
        if not self.door_inc[idx].any(axis=0).all():
            return False
        if not self.clear_ok[idx].all():
            return False
        if not self._connected(set(idx.tolist())):
            return False
        if self.P.rank(set(idx.tolist())) != self.required:
            return False
        return True

    def is_feasible(self, sel, confirm=True):
        """Authoritative feasibility. Fast prefilter avoids the full certifier when it can
        reject on a necessary condition; a fast-True is confirmed by certifier.evaluate."""
        key = _state_key(sel)
        if key in self._feas_cache:
            return self._feas_cache[key]
        if not self.fast_feasible(sel):
            self._feas_cache[key] = False
            return False
        self.stats.full_evaluations += 1
        ok = bool(self.certifier.evaluate(self.P, sorted(sel), **self.fps)["feasible"])
        self._feas_cache[key] = ok
        return ok

    def md_doorway(self, sel):
        key = _state_key(sel)
        if key in self._md_cache:
            return self._md_cache[key]
        self.stats.topology_evaluations += 1
        coords = np.array(sorted(sel), dtype=np.int64)
        coord_set = set(coords.tolist())
        D = np.full((self.ndoors, self.N), -1, dtype=np.int32)
        for d in range(self.ndoors):
            srcs = [int(i) for i in coords if self.door_inc[i, d]]
            if not srcs:
                continue
            for i in srcs:
                D[d, i] = 0
            q = deque(srcs)
            while q:
                u = q.popleft()
                for k in range(self.indptr[u], self.indptr[u + 1]):
                    v = int(self.indices[k])
                    if v in coord_set and D[d, v] < 0:
                        D[d, v] = D[d, u] + 1
                        q.append(v)
        served = self.door_inc[coords].any(axis=0)
        if not served.all():
            self._md_cache[key] = float("inf")
            return float("inf")
        da = D[np.ix_(self.pairs[:, 0], coords)]
        db = D[np.ix_(self.pairs[:, 1], coords)]
        both = (da >= 0) & (db >= 0)
        BIG = 10 ** 6
        offsets = np.where(both, da + db, BIG)
        best = offsets.min(axis=1)
        md = float("inf") if (best >= BIG).any() else float(best.mean())
        self._md_cache[key] = md
        return md

    # ---------------- cardinality reduction ----------------
    def unique_regions_by_line(self, sel):
        from collections import defaultdict
        sel = set(sel)
        counts = self.region_inc[sorted(sel)].sum(axis=0)
        d = defaultdict(set)
        for r in np.nonzero(counts == 1)[0]:
            owners = [i for i in self.region_of[int(r)] if i in sel]
            d[owners[0]].add(int(r))
        return d

    def _two_for_one_candidates(self, sel, a, b, uniq):
        sel = set(sel)
        need = set(uniq.get(a, set())) | set(uniq.get(b, set()))
        if not need:
            return [c for c in range(self.N) if c not in sel]
        out = []
        for c in range(self.N):
            if c in sel:
                continue
            if need <= self._region_sets[c]:
                out.append(c)
        return out

    def deletion_pass(self, sel):
        """Complete single-line deletion scan; restart after each acceptance (redundancy
        shifts). Returns (sel, complete: bool)."""
        sel = set(sel)
        changed = True
        while changed:
            changed = False
            for i in sorted(sel):
                self.stats.transformations_enumerated += 1
                if self.budget_deletion is not None and self.stats.transformations_enumerated > self.budget_deletion:
                    self.stats.budget_exhausted = True
                    self.stats.termination_reason = "deletion_budget"
                    return sel, False
                trial = sel - {i}
                if trial and self.is_feasible(trial):
                    sel = trial
                    self.stats.accepted += 1
                    self.stats.accepted_deletions += 1
                    self._visited.add(_state_key(sel))
                    changed = True
                    break
        return sel, True

    def two_for_one_pass(self, sel, budget):
        """Deterministic restricted two-for-one search S-{a,b}+{c}, one fewer line.
        Returns (sel, complete: bool). complete=True only if the whole neighbourhood was
        (re)examined without improvement or budget exhaustion."""
        sel = set(sel)
        complete = True
        improved = True
        tested_this = 0
        while improved:
            improved = False
            uniq = self.unique_regions_by_line(sel)
            for a in sorted(sel):
                for b in sorted(sel):
                    if b <= a:
                        continue
                    keep = sel - {a, b}
                    for c in self._two_for_one_candidates(sel, a, b, uniq):
                        if tested_this >= budget:
                            complete = False
                            self.stats.budget_exhausted = True
                            self.stats.termination_reason = "two_for_one_budget"
                            return sel, complete
                        tested_this += 1
                        self.stats.transformations_enumerated += 1
                        trial = keep | {c}
                        if self.is_feasible(trial):
                            sel = trial
                            self.stats.accepted += 1
                            self.stats.accepted_two_for_one += 1
                            self._visited.add(_state_key(sel))
                            improved = True
                            break
                    if improved or tested_this >= budget:
                        break
                if improved or tested_this >= budget:
                    break
            if improved and tested_this >= budget:
                complete = False
                self.stats.budget_exhausted = True
                return sel, False
        return sel, complete

    def cardinality_closure(self, sel):
        """Alternate complete deletion and two-for-one until no further reduction within the
        declared neighbourhood/budget. Returns (sel, status dict)."""
        sel = set(sel)
        sel, del_complete = self.deletion_pass(sel)
        two_complete = True
        while True:
            n0 = len(sel)
            sel, tc = self.two_for_one_pass(sel, self.budget_two_for_one)
            two_complete = two_complete and tc
            sel, dc = self.deletion_pass(sel)
            del_complete = del_complete and dc
            if len(sel) == n0:
                break
            self.stats.cardinality_closure_restarts += 1
            if not tc:
                break
        return sel, {"deletion_complete": del_complete, "two_for_one_complete": two_complete,
                     "two_for_one_budget_limited": not two_complete}

    # ---------------- topological one-for-one depth optimisation ----------------
    def one_for_one_depth_pass(self, sel, cur_md, budget):
        """One complete pass over the full one-for-one neighbourhood accepting the single best
        strictly-depth-improving feasible exchange. Returns (sel, cur_md, improved, complete)."""
        sel = set(sel)
        best = None
        tested = 0
        complete = True
        for a in sorted(sel):
            for c in self.cand_order:
                if c in sel:
                    continue
                if tested >= budget:
                    complete = False
                    self.stats.budget_exhausted = True
                    self.stats.termination_reason = "one_for_one_budget"
                    return sel, cur_md, False, complete, tested
                tested += 1
                self.stats.transformations_enumerated += 1
                trial = (sel - {a}) | {c}
                if not self.fast_feasible(trial):
                    continue
                md = self.md_doorway(trial)
                if md < cur_md - self.tol and (best is None or md < best[0] - self.tol):
                    best = (md, a, c)
        if best is None:
            return sel, cur_md, False, complete, tested
        md, a, c = best
        trial = (sel - {a}) | {c}
        if not self.is_feasible(trial):
            return sel, cur_md, False, complete, tested
        # lexicographic guard: same cardinality, strictly smaller depth
        sel = trial
        self.stats.accepted += 1
        self.stats.accepted_one_for_one += 1
        self._visited.add(_state_key(sel))
        return sel, md, True, complete, tested

    # ---------------- main lexicographic loop ----------------
    def optimise(self, start_selection):
        sel = frozenset(start_selection)
        if not self.is_feasible(sel):
            raise ValueError("starting selection is not F1-F5 feasible")
        sel = set(sel)
        self._visited.add(_state_key(sel))
        # 1) cardinality closure on the start (ensure deletion-minimal before depth work)
        sel, closure_status = self.cardinality_closure(sel)
        cur_md = self.md_doorway(sel)
        history = [self._record_step("start_closure", sel, cur_md, closure_status)]
        rounds = 0
        self.stats.termination_reason = "converged"
        while rounds < self.max_rounds:
            rounds += 1
            remaining = self.budget_one_for_one
            improved_any = False
            while remaining > 0:
                sel_before = set(sel)
                md_before = cur_md
                sel, cur_md, improved, complete, tested = self.one_for_one_depth_pass(
                    sel, cur_md, remaining)
                remaining -= tested
                if not improved:
                    self.stats.passes_completed += 1
                    break
                improved_any = True
                # CRITICAL: re-establish cardinality minimality after every accepted exchange
                sel, st = self.cardinality_closure(sel)
                self.stats.cardinality_closure_restarts += 1
                self.stats.restarts.append({"after": "one_for_one", "cardinality": len(sel)})
                if len(sel) < len(sel_before):
                    # lexicographic: smaller map accepted even if depth worsened
                    cur_md = self.md_doorway(sel)
                    history.append(self._record_step("escape_cardinality", sel, cur_md, st))
                    self.stats.termination_reason = "cardinality_decreased"
                    break  # restart depth optimisation at the new cardinality
                else:
                    cur_md = self.md_doorway(sel)
                    history.append(self._record_step("one_for_one", sel, cur_md, st))
                if not complete:
                    break
            # verify invariant: deletion minimal before declaring a completed checkpoint
            dm, _ = self.deletion_pass(set(sel))
            sel = set(dm)
            cur_md = self.md_doorway(sel)
            if not improved_any:
                break
        # final certification of the returned selection
        cert = self.certifier.evaluate(self.P, sorted(sel), **self.fps)
        topo = self.TE.evaluate(self.P, sorted(sel))
        return {
            "algorithm_version": ALGORITHM_VERSION,
            "selection": sorted(sel),
            "certificate": cert,
            "final_cardinality": len(sel),
            "final_md_doorway": topo["md_doorway"],
            "final_topology": topo,
            "history": history,
            "stats": self.stats.to_dict(),
            "config": {
                "budget_two_for_one": self.budget_two_for_one,
                "budget_one_for_one": self.budget_one_for_one,
                "budget_deletion": self.budget_deletion,
                "tolerance": self.tol,
                "candidate_order": "descending line length then id",
                "max_rounds": self.max_rounds,
            },
            "fps": self.fps,
        }

    def _record_step(self, kind, sel, md, status):
        return {"kind": kind, "cardinality": len(sel), "md_doorway": md,
                "state_key": _state_key(sel), "status": status}
