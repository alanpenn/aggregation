"""Hill 40 cardinality/topology alternation: shared search engine.

Experimental only. Builds reusable incidence structures over the frozen canonical Hill 40
problem and exposes feasibility checks, move operators (delete / two-for-one / one-for-one /
three-for-two) and a fast doorway mean-depth evaluator.

Design rules enforced here:
  * Fast feasibility uses EXACT semantics of the authoritative certifier for F1/F2/F5
    (incidence matrices built from the same cand_regions/cand_doors/permits used by
    certifier.evaluate), F3 via a BFS over the same _segment_graph adjacency, and F4 via the
    exact GF(2) winding rank (P.rank == CycleSignatures.rank, documented equal to the full
    validator). A fast-True result is ALWAYS re-confirmed by the full certifier.evaluate.
  * A fast filter must never reject a valid candidate: every acceptance path calls the full
    certifier.evaluate as the final arbiter, so no fast-True decision is trusted alone; fast
    rejection uses only conditions that are necessary for F1-F5 (so it is conservative-safe).
  * No angular metric is computed anywhere.

This module modifies NO production code; it imports the frozen canonical core/certifier/
topological evaluator unchanged.
"""
import os
import sys
from collections import deque
from itertools import combinations
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"
sys.path.insert(0, str(REST))

import numpy as np

import canonical_core_restored as core
import certifier
import topological_eval as TE

COVER_PATH = (Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/work/"
              "hill40-cover/a30e073331c3b3d636d325e22ee1fec0b15858c0b67b5e90fc27629e011a44b2/cover.json")

# Frozen historical selections (read from saved records, not reconstructed).
COMPACT32 = [5, 18, 55, 85, 96, 169, 188, 191, 206, 207, 234, 351, 376, 378, 408, 420, 435,
             471, 543, 732, 777, 794, 828, 873, 898, 921, 946, 1141, 1288, 1308, 1364, 1419]
OPTIMISED32 = [206, 207, 376, 420, 435, 471, 543, 564, 591, 615, 633, 732, 777, 828, 873, 921,
               1028, 1039, 1049, 1072, 1075, 1195, 1263, 1288, 1342, 1362, 1382, 1400, 1417,
               1439, 1486, 1490]


def load_problem():
    P = core.canonical_hill40_problem(str(COVER_PATH))
    fps = {"settlement_fp": core.settlement_fingerprint(P),
           "candidate_fp": core.candidate_pool_fingerprint(P)}
    return P, fps


class Engine:
    """Incidence/adjacency structures over the frozen Hill 40 problem."""

    def __init__(self, P, fps):
        self.P = P
        self.fps = fps
        self.N = len(P.lines)
        self.nregions = len(P.regions)
        self.ndoors = len(P.doors)
        self.required = P.required
        self.permits = [P.clear.permits_exact(l.start, l.end) for l in P.lines]
        self.clear_ok = np.array(self.permits, dtype=bool)

        # incidence matrices (exact, identical to certifier semantics)
        self.region_inc = np.zeros((self.N, self.nregions), dtype=bool)
        for i, cs in enumerate(P.cand_regions):
            for r in cs:
                self.region_inc[i, r] = True
        self.door_inc = np.zeros((self.N, self.ndoors), dtype=bool)
        for i, ds in enumerate(P.cand_doors):
            for d in ds:
                self.door_inc[i, d] = True
        # region -> candidate incidence (for unique-coverage detection)
        self.region_of = [sorted(np.nonzero(self.region_inc[:, r])[0].tolist())
                          for r in range(self.nregions)]
        self.door_of = [sorted(np.nonzero(self.door_inc[:, d])[0].tolist())
                        for d in range(self.ndoors)]

        # adjacency (CSR) of candidate intersection/contact graph
        deg = np.zeros(self.N, dtype=np.int64)
        for i, j in P.graph.edges:
            deg[i] += 1
            deg[j] += 1
        self.indptr = np.zeros(self.N + 1, dtype=np.int64)
        np.cumsum(deg, out=self.indptr[1:])
        self.indices = np.empty(int(self.indptr[-1]), dtype=np.int64)
        fill = self.indptr[:-1].copy()
        for i, j in P.graph.edges:
            self.indices[fill[i]] = j
            fill[i] += 1
            self.indices[fill[j]] = i
            fill[j] += 1

        self.pairs = np.array(list(combinations(range(self.ndoors), 2)), dtype=np.int64)

        # instrumented counters
        self.reset_stats()

    def reset_stats(self):
        self.stats = {"certifier_calls": 0, "full_certifier_calls": 0, "distinct_maps": set(),
                      "fast_reject": 0, "fast_ok": 0}

    # ---- fast connectivity over candidate graph ----
    def connected(self, idx_set):
        idx_set = set(idx_set)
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
                    seen.add(v)
                    dq.append(v)
        return len(seen) == len(idx_set)

    # ---- fast F1-F5 prefilter (conservative; never rejects a valid candidate) ----
    def fast_feasible(self, sel):
        idx = np.array(sorted(sel), dtype=int)
        if len(idx) == 0:
            return False
        if not self.region_inc[idx].any(axis=0).all():
            return False
        if not self.door_inc[idx].any(axis=0).all():
            return False
        if not self.clear_ok[idx].all():
            return False
        if not self.connected(set(idx.tolist())):
            return False
        if self.P.rank(set(idx.tolist())) != self.required:
            return False
        return True

    # ---- authoritative feasibility: full certifier (final arbiter) ----
    def cert(self, sel):
        self.stats["certifier_calls"] += 1
        return certifier.evaluate(self.P, sorted(sel), **self.fps)

    def is_feasible(self, sel, memo=None):
        """Authoritative feasibility with memoisation over sorted selection."""
        sel = frozenset(sel)
        if memo is not None and sel in memo:
            return memo[sel]
        self.stats["distinct_maps"].add(tuple(sorted(sel)))
        fast = self.fast_feasible(sel)
        if not fast:
            self.stats["fast_reject"] += 1
            if memo is not None:
                memo[sel] = False
            return False
        self.stats["fast_ok"] += 1
        self.stats["full_certifier_calls"] += 1
        ok = certifier.evaluate(self.P, sorted(sel), **self.fps)["feasible"]
        if memo is not None:
            memo[sel] = ok
        return ok

    # ---- fast doorway mean depth (same convention as topological_eval.md_doorway) ----
    def door_depths_matrix(self, sel):
        s = set(sel)
        D = np.full((self.ndoors, self.N), -1, dtype=np.int32)
        for d in range(self.ndoors):
            srcs = [i for i in s if self.door_inc[i, d]]
            if not srcs:
                continue
            for i in srcs:
                D[d, i] = 0
            q = deque(srcs)
            while q:
                u = q.popleft()
                for k in range(self.indptr[u], self.indptr[u + 1]):
                    v = int(self.indices[k])
                    if v in s and D[d, v] < 0:
                        D[d, v] = D[d, u] + 1
                        q.append(v)
        return D

    def md_doorway_fast(self, sel):
        sel = sorted(sel)
        coords = np.array(sel, dtype=np.int64)
        D = self.door_depths_matrix(sel)
        # door served = some selected line has positive interior incidence; door_inc already
        # encodes the positive-interior rule (cand_doors), identical to the certifier F2 test.
        served = self.door_inc[coords].any(axis=0)
        if not served.all():
            return float("inf")
        # same convention as topological_eval.md_doorway: a doorway pair's depth is the
        # minimum over a SINGLE shared line L of dist(a,L)+dist(b,L). This requires k == j.
        da = D[np.ix_(self.pairs[:, 0], coords)]   # (pairs, lines) dist from door a to line
        db = D[np.ix_(self.pairs[:, 1], coords)]   # (pairs, lines) dist from door b to line
        both = (da >= 0) & (db >= 0)               # (pairs, lines) same-line reachability
        BIG = 10 ** 6
        offsets = np.where(both, da + db, BIG)     # (pairs, lines) per shared line
        best = offsets.min(axis=1)                 # (pairs,)
        if (best >= BIG).any():
            return float("inf")
        return float(best.mean())

    def door_region_mask(self, d):  # unused helper kept for clarity
        return np.zeros(self.nregions, dtype=bool)

    # ---- topology record (authoritative, from topological_eval) ----
    def topology(self, sel):
        return TE.evaluate(self.P, sorted(sel))

    # ---- candidate ordering helpers ----
    def unique_regions(self, sel):
        """Regions covered by exactly one selected line -> {region: candidate}."""
        sel = set(sel)
        counts = self.region_inc[sorted(sel)].sum(axis=0)
        uniq = {}
        for r in np.nonzero(counts == 1)[0]:
            owners = [i for i in self.region_of[int(r)] if i in sel]
            uniq[int(r)] = owners[0]
        return uniq

    def lines_cover_unique(self, sel):
        return set(self.unique_regions(sel).values())

    def uniq_regions_by_line(self, sel):
        """{line: set(regions it is the sole coverer of)} for the given selection."""
        from collections import defaultdict
        d = defaultdict(set)
        for r, l in self.unique_regions(sel).items():
            d[l].add(r)
        return d

    def two_for_one_candidates(self, sel, a, b, uniq_by_line):
        """Candidate c (not selected) that could replace {a,b}: must cover all regions
        uniquely covered by a or b (necessary for F1). Returns deterministic sorted list.
        This is a SUPERSET of possible F1-valid replacements (conservative, never misses)."""
        sel = set(sel)
        need = set(uniq_by_line.get(a, set())) | set(uniq_by_line.get(b, set()))
        if not need:
            return [c for c in range(self.N) if c not in sel]
        out = []
        for c in range(self.N):
            if c in sel:
                continue
            if need <= set(self.P.cand_regions[c]):
                out.append(c)
        return out


def _sorted(sel):
    return sorted(sel)


def save_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        import json
        json.dump(obj, f, indent=1, default=str)
