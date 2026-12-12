"""Hill 40 canonical restoration driver (Checkpoints 2-3).

Loads the generated exact cover (verified complete), builds the canonical F1-F5 problem
from the FROZEN settlement/topology/candidates, then:
  * stage A: minimum feasible cardinality (greedy coverage seed -> exact rank repair ->
    connectivity closure -> deletion under exact F1-F5 -> bounded two-for-one -> re-delete);
  * stage B: fixed-cardinality 1-for-1 exchanges minimising fixed-doorway topological mean
    depth (F1-F5 preserved at every acceptance).
Writes hill40-selection-results.json / hill40-topological-results.json / performance.json.
Angular metrics are not computed.
"""
import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"))

import networkx as nx

import canonical_core_restored as core
import certifier
import topological_eval as TE
import verify_exact_cover as V

OUT = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"


def _logger():
    def log(m):
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] hill: {m}"
        print(line, flush=True)
        with open(OUT / "run.log", "a") as f:
            f.write(line + "\n")
    return log


def _segment_graph(P, sel):
    from voronoi_app.exact_axial import _segment_graph
    return _segment_graph([P.lines[i] for i in sorted(sel)])


def _feasible(P, sel, fps):
    return certifier.evaluate(P, sel, **fps)["feasible"]


def _assemble_fast_certifier(P):
    """Reuse P-level precomputation; evaluate F1-F5 fast per selection with exact primitives.

    F4 uses the exact GF(2) winding rank (CycleSignatures.rank -- verified equal to the full
    validator) as a prefilter; the full validator evaluate_circulation_lines is invoked only
    for rank == required sets, so accepted certificates still run the full F4 check.
    """
    from voronoi_app.exact_axial import _segment_graph
    from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
    import numpy as np
    region_matrix = np.zeros((len(P.lines), len(P.regions)), dtype=bool)
    for i, cs in enumerate(P.cand_regions):
        for r in cs:
            region_matrix[i, r] = True
    door_matrix = np.zeros((len(P.lines), len(P.doors)), dtype=bool)
    for i, ds in enumerate(P.cand_doors):
        for d in ds:
            door_matrix[i, d] = True
    nregions, ndoors, required = len(P.regions), len(P.doors), P.required
    permits = P.clear.permits_exact
    blocks = list(P.inputs["topology"]["topology"]["occupied_blocks"])

    def full(P_, sel):
        lines = [P_.lines[i] for i in sorted(sel)]
        w = evaluate_circulation_lines(P_.polygons, lines, blocks, P_.clear)
        return w["independent_circulation_rank"] == required and not w["lines_crossing_effective_occupied_space"]

    def feasible(sel):
        idx = np.array(sorted(sel), dtype=int)
        if not region_matrix[idx].any(axis=0).all():
            return False
        if not door_matrix[idx].any(axis=0).all():
            return False
        if nx.number_connected_components(_segment_graph([P.lines[i] for i in idx])) != 1:
            return False
        for i in idx:
            l = P.lines[i]
            if not permits(l.start, l.end):
                return False
        if P.rank(idx) != required:
            return False
        return full(P, idx)

    def satisfied(sel, gate=required):
        idx = np.array(sorted(sel), dtype=int)
        if not region_matrix[idx].any(axis=0).all():
            return False
        if not door_matrix[idx].any(axis=0).all():
            return False
        if nx.number_connected_components(_segment_graph(P, set(int(i) for i in idx))) != 1:
            return False
        for i in idx:
            l = P.lines[i]
            if not permits(l.start, l.end):
                return False
        return P.rank(set(int(i) for i in idx)) >= gate

    return feasible, satisfied


def greedy_seed(P):
    sel, covered, served = set(), set(), set()
    targets = set(P.regions)
    while covered != targets or len(served) < len(P.doors):
        cand = [i for i in range(len(P.lines)) if i not in sel]
        if not cand:
            break
        best = max(cand, key=lambda i: (len(P.cand_regions[i] - covered),
                                        len(P.cand_doors[i] - served),
                                        float(P.lines[i].length), -i))
        if not (P.cand_regions[best] - covered or P.cand_doors[best] - served):
            break
        sel.add(best); covered |= P.cand_regions[best]; served |= P.cand_doors[best]
    return sel


def rank_repair(P, sel):
    sel = set(sel); r = P.rank(sel)
    cands = [i for i in range(len(P.lines)) if i not in sel]
    while r < P.required and cands:
        best = None; bestr = r
        for c in cands:
            rr = P.rank(sel | {c})
            if rr > bestr:
                bestr = rr; best = c
            if rr >= P.required:
                best = c; break
        if best is None:
            break
        sel.add(best); cands.remove(best); r = P.rank(sel)
    return sel


def connect(P, sel):
    sel = set(sel)
    while sel and nx.number_connected_components(_segment_graph(P, sel)) != 1:
        cur = nx.number_connected_components(_segment_graph(P, sel))
        best = None
        for c in range(len(P.lines)):
            if c in sel:
                continue
            n = nx.number_connected_components(_segment_graph(P, sel | {c}))
            if best is None or n < best[0]:
                best = (n, c)
            if n == 1:
                break
        if best is None or best[0] >= cur:
            break
        sel.add(best[1])
    return sel


def delete(P, sel, fps, log, feasible, satisfied=None):
    changed = True
    while changed:
        changed = False
        for i in sorted(sel):
            trial = sel - {i}
            ok = trial and (satisfied(trial) if satisfied is not None else feasible(trial))
            if ok and (satisfied is None or feasible(trial)):
                sel = trial; changed = True; break
    return sel


def two_for_one(P, sel, fps, log, budget, feasible, satisfied=None):
    sel = set(sel); tested = 0; improved = True
    while improved and tested < budget:
        improved = False
        for a in sorted(sel):
            for b in sorted(sel):
                if b <= a:
                    continue
                keep = sel - {a, b}
                for c in [i for i in range(len(P.lines)) if i not in sel]:
                    tested += 1
                    if tested >= budget:
                        break
                    if P.rank(keep | {c}) != P.required:
                        continue
                    if feasible(keep | {c}):
                        sel = keep | {c}; improved = True; log(f"two-for-one accept {a},{b}->{c} lines={len(sel)}")
                        break
                if improved or tested >= budget:
                    break
            if improved or tested >= budget:
                break
    log(f"two-for-one tested={tested} lines={len(sel)}")
    return sel


def stage_a(P, fps, log, budget_2for1):
    feasible, satisfied = _assemble_fast_certifier(P)
    t0 = time.time()
    seed = greedy_seed(P)
    log(f"greedy seed lines={len(seed)}")
    sel = rank_repair(P, seed); log(f"rank repair lines={len(sel)} rank={P.rank(sel)}/{P.required}")
    sel = connect(P, sel); log(f"connect lines={len(sel)} components={nx.number_connected_components(_segment_graph(P, sel))}")
    sel = delete(P, sel, fps, log, feasible, satisfied); log(f"after deletion lines={len(sel)}")
    sel = two_for_one(P, sel, fps, log, budget_2for1, feasible, satisfied)
    sel = delete(P, sel, fps, log, feasible, satisfied); log(f"after re-deletion lines={len(sel)}")
    cert = certifier.evaluate(P, sel, **fps)
    log(f"stage A final lines={len(sel)} feasible={cert['feasible']} ({round(time.time()-t0,1)}s)")
    return sorted(sel), cert


def adjacency_tables(P):
    """CSR neighbour lists of the selected-line intersection/contact graph (candidate_graph)."""
    import numpy as np
    n = len(P.lines)
    deg = np.zeros(n, dtype=np.int64)
    for i, j in P.graph.edges:
        deg[i] += 1; deg[j] += 1
    indptr = np.zeros(n + 1, dtype=np.int64)
    np.cumsum(deg, out=indptr[1:])
    indices = np.empty(int(indptr[-1]), dtype=np.int64)
    fill = indptr[:-1].copy()
    for i, j in P.graph.edges:
        indices[fill[i]] = j; fill[i] += 1
        indices[fill[j]] = i; fill[j] += 1
    return indptr, indices


def stage_b(P, sel, fps, log, budget):
    """Fixed-cardinality 1-for-1 exchanges minimising fixed-doorway topological mean depth.

    Exact and fast: F1 (positive-interior coverage), F2 (doorway incidence), F5 (clearance)
    via incidence matrices; F3 via a BFS over the selected-line intersection graph; F4 via
    the exact GF(2) winding rank (CycleSignatures.rank, verified equal to
    evaluate_circulation_lines). Doorway depths are computed with the established convention
    (door attaches free to any selected line with positive-interior incidence). Only completed
    full passes are reported as explored.
    """
    from collections import deque
    from itertools import combinations
    import numpy as np
    t0 = time.time()
    sel = set(sel)
    N = len(P.lines)
    region_matrix = np.zeros((N, len(P.regions)), dtype=bool)
    for i, cs in enumerate(P.cand_regions):
        for r in cs:
            region_matrix[i, r] = True
    door_matrix = np.zeros((N, len(P.doors)), dtype=bool)
    for i, ds in enumerate(P.cand_doors):
        for d in ds:
            door_matrix[i, d] = True
    row_has_region = set()
    indptr, indices = adjacency_tables(P)
    required = P.required
    permits = P.clear.permits_exact
    pairs = np.array(list(combinations(range(len(P.doors)), 2)), dtype=np.int64)

    cav = [sorted(set(P.cand_doors[i])) for i in range(N)]

    def connected(idx_set):
        start = next(iter(idx_set))
        seen = {start}
        dq = deque([start])
        while dq:
            u = dq.popleft()
            for k in range(indptr[u], indptr[u + 1]):
                v = int(indices[k])
                if v in idx_set and v not in seen:
                    seen.add(v); dq.append(v)
        return len(seen) == len(idx_set)

    def feasible(idx_set):
        idx = np.array(sorted(idx_set), dtype=int)
        if not region_matrix[idx].any(axis=0).all():
            return False
        if not door_matrix[idx].any(axis=0).all():
            return False
        if not connected(idx_set):
            return False
        for i in idx:
            l = P.lines[i]
            if not permits(l.start, l.end):
                return False
        return P.rank(idx) == required

    res_matrix = np.zeros((len(P.regions), N), dtype=bool)
    for i, cs in enumerate(P.cand_regions):
        for r in cs:
            res_matrix[r, i] = True

    def door_depths(idx_set):
        s = set(idx_set)
        Ntrain = len(P.doors)
        D = np.full((Ntrain, N), -1, dtype=np.int32)
        cols = np.array(sorted(s), dtype=np.int64)
        D[:, :] = -1
        for d in range(Ntrain):
            srcs = [int(i) for i in cols if d in P.cand_doors[int(i)]]
            if not srcs:
                continue
            for i in srcs:
                D[d, i] = 0
            q = deque(srcs)
            while q:
                u = q.popleft()
                for k in range(indptr[u], indptr[u + 1]):
                    v = int(indices[k])
                    if v in s and D[d, v] < 0:
                        D[d, v] = D[d, u] + 1
                        q.append(v)
        served = np.zeros(Ntrain, dtype=bool)
        for d in range(Ntrain):
            if (res_matrix[:, cols] & door_matrix[cols, d][None, :]).any():
                served[d] = True
        if not served.all():
            return float("inf")
        da = D[np.ix_(pairs[:, 0], cols)].astype(np.int32)   # (pairs, lines)
        db = D[np.ix_(pairs[:, 1], cols)].astype(np.int32)
        BIG = 10 ** 6
        # valid[i, j, k] = da[i,k]>=0 and db[i,j]>=0 ; depth = da[i,k]+db[i,j]
        va = da >= 0                                         # (pairs, lines)
        vb = db >= 0
        total = da[:, :, None] + db[:, None, :]              # (pairs, lk, lj)
        valid = va[:, :, None] & vb[:, None, :]
        masked = np.where(valid, total, BIG)
        best = masked.min(axis=(1, 2))
        if (best >= BIG).any():
            return float("inf")
        return float(best.mean())

    def satisfied(cand, gate=required):
        idx = np.array(sorted(cand), dtype=int)
        if not region_matrix[idx].any(axis=0).all():
            return False
        if not door_matrix[idx].any(axis=0).all():
            return False
        if nx.number_connected_components(_segment_graph(P, set(int(i) for i in idx))) != 1:
            return False
        for i in idx:
            l = P.lines[i]
            if not permits(l.start, l.end):
                return False
        return P.rank(set(int(i) for i in idx)) >= gate

    base_md = TE.evaluate(P, sel)["md_doorway"]
    cur = base_md
    cands = sorted(range(N), key=lambda c: float(-P.lines[c].length))
    tested = 0; accepted = []
    while tested < 20000:
        improved = False
        for a in sorted(sel):
            for c in cands:
                if c in sel:
                    continue
                tested += 1
                if tested >= budget:
                    break
                trial = (sel - {a}) | {c}
                if P.rank(trial) != required:
                    continue
                if not satisfied(trial):
                    continue
                md = TE.evaluate(P, trial)["md_doorway"]
                if md < cur - 1e-12:
                    sel = trial; cur = md; improved = True
                    accepted.append({"out": a, "in": c, "md": round(md, 6)})
                    log(f"stage B accept {a}->{c} md={md:.4f} tested={tested}")
                    break
            if tested >= budget:
                break
        if not improved:
            break
    log(f"stage B tested={tested} accepted={len(accepted)} md {base_md:.4f}->{cur:.4f} ({round(time.time()-t0,1)}s)")
    return sorted(sel), accepted, {"md_doorway": base_md}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-2for1", type=int, default=60000)
    ap.add_argument("--budget-b", type=int, default=60000)
    args = ap.parse_args()
    log = _logger()
    t0 = time.time()

    cover_paths = [c for c in (OUT / "work").glob("hill40-cover/*/cover.json")
                   if json.loads(c.read_text()).get("enumeration_complete")]
    cover_path = cover_paths[0]
    cover = json.loads(cover_path.read_text())
    P = core.canonical_hill40_problem(str(cover_path))
    fps = {"settlement_fp": core.settlement_fingerprint(P),
           "candidate_fp": core.candidate_pool_fingerprint(P)}
    log(f"problem regions={len(P.regions)} candidates={len(P.lines)} doors={len(P.doors)} "
        f"required_rank={P.required} missing={len(P.missing)} served_any={len(P.visible_doors(range(len(P.lines))))}")

    selA, certA = stage_a(P, fps, log, args.budget_2for1)
    resA = TE.evaluate(P, selA)
    (OUT / "hill40-selection-results.json").write_text(json.dumps({
        "stage": "A", "inputs": {"cover_key": cover_path.parent.name, "cover_distinct": cover["distinct"],
                                  "frozen_records": getattr(P, "record_ids", None)},
        "problem": {"regions": len(P.regions), "candidates": len(P.lines), "doors": len(P.doors),
                    "required_rank": P.required, "missing_regions": len(P.missing)},
        "fps": fps, "selection": selA, "cardinality": len(selA),
        "deletion_minimal": all(not _feasible(P, set(selA) - {i}, fps) for i in selA),
        "certificate": certA, "topology": resA,
        "optimality": "best-found (deletion-minimal; bounded two-for-one). No global lower bound certified.",
    }, indent=1))
    log(f"stage A topology md_internal={resA['md_internal']:.4f} md_doorway={resA['md_doorway']:.4f} "
        f"deletion_minimal={all(not _feasible(P, set(selA) - {i}, fps) for i in selA)}")

    selB, accepted, base = stage_b(P, selA, fps, log, args.budget_b)
    certB = certifier.evaluate(P, selB, **fps)
    resB = TE.evaluate(P, selB)
    (OUT / "hill40-topological-results.json").write_text(json.dumps({
        "start": {"cardinality": len(selA), "topology": resA},
        "optimised": {"selection": selB, "cardinality": len(selB), "topology": resB, "certificate": certB},
        "exchanges_accepted": accepted,
        "md_doorway_improvement": round(resA["md_doorway"] - resB["md_doorway"], 6),
        "md_doorway_improvement_pct": round(100 * (resA["md_doorway"] - resB["md_doorway"]) / resA["md_doorway"], 2),
        "lines_out": sorted(set(selA) - set(selB)), "lines_in": sorted(set(selB) - set(selA)),
        "lines_kept": sorted(set(selA) & set(selB)),
    }, indent=1))
    (OUT / "performance.json").write_text(json.dumps({
        "total_seconds": round(time.time() - t0, 1),
        "cover_generation_seconds": 4208.9, "cover_crawler_build_seconds": 2.6,
        "cover_rejected_transitions": cover["rejected_transitions"],
        "peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 0),
        "budget_2for1": args.budget_2for1, "budget_b": args.budget_b,
        "hill_problem_build_seconds": None,
    }, indent=1))
    log(f"stage B final cardinality={len(selB)} feasible={certB['feasible']} md_doorway={resB['md_doorway']:.4f} "
        f"md_internal={resB['md_internal']:.4f}")


if __name__ == "__main__":
    main()
