"""Per-terrain canonical pipeline: Stage A (min feasible cardinality under F1-F5),
Stage B (fixed-cardinality topological mean-depth exchanges), full certification + replay.

Generalises the restoration's hill40_restoration.py to any terrain. Uses the exact cover
in <terrain>/work/cover/<key>/cover.json. Writes per-terrain JSON artefacts. No angular
metric is computed anywhere in this module.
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
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
sys.path.insert(0, str(HERE))

import networkx as nx

import canonical_problem as CP
import certifier
import topological_eval as TE
import terrain_inputs as TI

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"


def _seg(P, sel):
    from voronoi_app.exact_axial import _segment_graph
    return _segment_graph([P.lines[i] for i in sorted(sel)])


# ---------------- Stage A search primitives (identical semantics to restoration) ----------
def _matrices(P):
    import numpy as np
    N = len(P.lines)
    region_matrix = np.zeros((N, len(P.regions)), dtype=bool)
    for i, cs in enumerate(P.cand_regions):
        for r in cs:
            region_matrix[i, r] = True
    door_matrix = np.zeros((N, len(P.doors)), dtype=bool)
    for i, ds in enumerate(P.cand_doors):
        for d in ds:
            door_matrix[i, d] = True
    return region_matrix, door_matrix


def fast_feasible(P):
    from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
    import numpy as np
    region_matrix, door_matrix = _matrices(P)
    required = P.required
    permits = P.clear.permits_exact
    blocks = list(P.inputs["topology"]["topology"]["occupied_blocks"])

    def full(sel):
        lines = [P.lines[i] for i in sorted(sel)]
        w = evaluate_circulation_lines(P.polygons, lines, blocks, P.clear)
        return w["independent_circulation_rank"] == required and not w["lines_crossing_effective_occupied_space"]

    def satisfied(sel, gate=None):
        gate = required if gate is None else gate
        idx = np.array(sorted(sel), dtype=int)
        if not region_matrix[idx].any(axis=0).all():
            return False
        if not door_matrix[idx].any(axis=0).all():
            return False
        if nx.number_connected_components(_seg(P, set(int(i) for i in idx))) != 1:
            return False
        for i in idx:
            l = P.lines[i]
            if not permits(l.start, l.end):
                return False
        return P.rank(set(int(i) for i in idx)) >= gate

    def feasible(sel):
        return satisfied(sel, required) and P.rank(set(sel)) == required and full(sel)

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


def rank_repair(P, sel, log=None, pair_limit=4000):
    """Greedily add lines maximising the exact GF(2) winding rank until required is met.

    Prefers single lines that raise the rank. If no single line does, searches bounded
    2-line additions (the winding classes are geometric closures that frequently need two
    supporting lines) and applies the smallest pair that reaches (or maximises) the rank.
    """
    sel = set(sel); r = P.rank(sel)
    while r < P.required:
        cands = [i for i in range(len(P.lines)) if i not in sel]
        best = None; bestr = r
        for c in cands:
            rr = P.rank(sel | {c})
            if rr > bestr:
                bestr = rr; best = (c,)
            if rr >= P.required:
                best = (c,); bestr = rr; break
        if best is None:
            # bounded two-line combinations
            import itertools
            tries = 0; pair = None; pr = r
            for a, b in itertools.combinations(cands, 2):
                tries += 1
                if tries > pair_limit:
                    break
                rr = P.rank(sel | {a, b})
                if rr > pr:
                    pr = rr; pair = (a, b)
                if rr >= P.required:
                    break
            if pair is None:
                break
            best = pair; bestr = pr
        sel.update(best); r = bestr
        if log:
            log(f"rank repair add {best} rank={r}/{P.required}")
    return sel


def connect(P, sel):
    sel = set(sel)
    while sel and nx.number_connected_components(_seg(P, sel)) != 1:
        cur = nx.number_connected_components(_seg(P, sel))
        best = None
        for c in range(len(P.lines)):
            if c in sel:
                continue
            n = nx.number_connected_components(_seg(P, sel | {c}))
            if best is None or n < best[0]:
                best = (n, c)
            if n == 1:
                break
        if best is None or best[0] >= cur:
            break
        sel.add(best[1])
    return sel


def delete(P, log, feasible, satisfied, sel):
    changed = True; removed = 0
    while changed:
        changed = False
        for i in sorted(sel):
            trial = sel - {i}
            if trial and satisfied(trial) and feasible(trial):
                sel = trial; changed = True; removed += 1; break
    return sel, removed


def two_for_one(P, log, feasible, budget, sel):
    sel = set(sel); tested = 0; improved = True; accepted = 0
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
                        sel = keep | {c}; improved = True; accepted += 1
                        log(f"two-for-one accept {a},{b}->{c} lines={len(sel)}")
                        break
                if improved or tested >= budget:
                    break
            if improved or tested >= budget:
                break
    log(f"two-for-one tested={tested} accepted={accepted} lines={len(sel)}")
    return sel, tested, accepted


def stage_a(P, fps, log, budget_2for1):
    feasible, satisfied = fast_feasible(P)
    t0 = time.time()
    seed = greedy_seed(P)
    sel = rank_repair(P, seed, log)
    sel = connect(P, sel)
    if P.rank(sel) < P.required:
        sel = rank_repair(P, sel, log)
    log(f"seed={len(seed)} after repair+connect={len(sel)} rank={P.rank(sel)}/{P.required}")
    sel, removed = delete(P, log, feasible, satisfied, sel); log(f"deletion removed={removed} lines={len(sel)}")
    sel, tested, accepted = two_for_one(P, feasible=feasible, log=log, budget=budget_2for1, sel=sel)
    sel, removed2 = delete(P, log, feasible, satisfied, sel); log(f"re-deletion removed={removed2} lines={len(sel)}")
    cert = certifier.evaluate(P, sel, **fps)
    return sorted(sel), cert, {"greedy_seed": len(seed), "deletion_removed": removed,
                               "two_for_one_tested": tested, "two_for_one_accepted": accepted,
                               "re_deletion_removed": removed2, "seconds": round(time.time() - t0, 1)}


def deletion_minimal(P, fps, sel):
    fails = []
    for i in sel:
        c = certifier.evaluate(P, set(sel) - {i}, **fps)
        if c["feasible"]:
            fails.append(i)
    return len(fails) == 0, fails


# ---------------- Stage B (fixed-cardinality topological optimisation) -----------------
def stage_b(P, fps, log, sel, budget):
    import numpy as np
    from collections import deque
    from itertools import combinations
    feasible, satisfied = fast_feasible(P)
    indptr, indices = adjacency_tables(P)
    N = len(P.lines)
    pairs = np.array(list(combinations(range(len(P.doors)), 2)), dtype=np.int64)
    sel = set(sel)
    base = TE.evaluate(P, sel)["md_doorway"]
    cur = base
    cands = sorted(range(N), key=lambda c: float(-P.lines[c].length))
    tested = 0; accepted = []
    while tested < budget:
        improved = False
        for a in sorted(sel):
            for c in cands:
                if c in sel:
                    continue
                tested += 1
                if tested >= budget:
                    break
                trial = (sel - {a}) | {c}
                if P.rank(trial) != P.required:
                    continue
                if not satisfied(trial):
                    continue
                md = TE.evaluate(P, trial)["md_doorway"]
                if md < cur - 1e-12 and feasible(trial):
                    sel = trial; cur = md; improved = True
                    accepted.append({"out": a, "in": c, "md": round(md, 6)})
                    log(f"stage B accept {a}->{c} md={md:.4f} tested={tested}")
                    break
            if tested >= budget:
                break
        if not improved:
            break
    log(f"stage B tested={tested} accepted={len(accepted)} md {base:.4f}->{cur:.4f}")
    return sorted(sel), accepted, {"md_doorway": base, "tested": tested}


def adjacency_tables(P):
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


# ---------------- extended topological statistics --------------------------------------
def topo_stats(P, sel):
    import numpy as np
    from itertools import combinations
    adj = TE.axial_adjacency(P, sel)
    sel = set(sel)
    if not sel:
        return {}
    md = TE.evaluate(P, sel)
    degs = [len(adj[i]) for i in sel]
    comps = nx.number_connected_components(P.graph.subgraph(sorted(sel)))
    dist_all = {}
    diam = 0; unreach = 0
    for s in sel:
        d = nx.single_source_shortest_path_length(P.graph.subgraph(sorted(sel)), s)
        dist_all[s] = d
        diam = max(diam, max(d.values()))
        unreach += len(sel) - len(d)
    # doorway depth distribution from TE
    dist = md["md_doorway_distribution"]
    pairs = len(P.doors) * (len(P.doors) - 1) // 2
    zero = dist.get(0, dist.get("0", 0))
    out = dict(md)
    out.update({
        "mean_axial_degree": sum(degs) / len(degs) if degs else 0,
        "graph_diameter": diam,
        "components": comps,
        "unordered_pairs": pairs,
        "zero_depth_pairs": zero,
        "zero_depth_proportion": (zero / md["md_doorway_pairs"]) if md["md_doorway_pairs"] else None,
    })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("terrain")
    ap.add_argument("--budget-2for1", type=int, default=80000)
    ap.add_argument("--budget-b", type=int, default=80000)
    args = ap.parse_args()
    out = BASE / args.terrain
    out.mkdir(parents=True, exist_ok=True)

    def log(m):
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {args.terrain}: {m}"
        print(line, flush=True)
        with open(out / "run.log", "a") as f:
            f.write(line + "\n")

    inputs, prov = TI.load_terrain(args.terrain)
    covers = [c for c in (out / "work" / "cover").glob("*/cover.json")
              if json.loads(c.read_text()).get("enumeration_complete")]
    if not covers:
        raise SystemExit(f"no complete exact cover for {args.terrain}")
    cover_path = covers[0]
    cover = json.loads(cover_path.read_text())
    if not cover.get("ready"):
        raise SystemExit(f"{args.terrain} cover not ready (unresolved/coverage): {cover.get('unresolved')}")
    t_build = time.time()
    P = CP.canonical_terrain_problem(args.terrain, str(cover_path), inputs)
    build_s = round(time.time() - t_build, 1)
    fps = {"settlement_fp": TI.settlement_fingerprint(inputs),
           "candidate_fp": TI.candidate_pool_fingerprint(inputs)}
    log(f"problem regions={len(P.regions)} candidates={len(P.lines)} doors={len(P.doors)} "
        f"required_rank={P.required} missing={len(P.missing)} served_any={len(P.visible_doors(range(len(P.lines))))} build={build_s}s")

    selA, certA, searchA = stage_a(P, fps, log, args.budget_2for1)
    resA = topo_stats(P, selA)
    dm, dm_fails = deletion_minimal(P, fps, selA)
    (out / "selection-results.json").write_text(json.dumps({
        "terrain": args.terrain, "stage": "A",
        "inputs": {"cover_key": cover_path.parent.name, "cover_distinct": cover["distinct"],
                   "records_dir": prov["records_dir"], "record_ids": prov["record_ids"]},
        "problem": {"regions": len(P.regions), "candidates": len(P.lines), "doors": len(P.doors),
                    "required_rank": P.required, "missing_regions": len(P.missing)},
        "fps": fps, "selection": selA, "cardinality": len(selA),
        "search": searchA, "budgets": {"two_for_one": args.budget_2for1},
        "deletion_minimal": dm, "deletion_minimal_failures": dm_fails,
        "certificate": certA, "topology": resA,
        "optimality": "best-found (deletion-minimal; bounded two-for-one). No global lower bound certified.",
        "build_seconds": build_s,
    }, indent=1))
    log(f"stage A cardinality={len(selA)} feasible={certA['feasible']} deletion_minimal={dm} "
        f"md_doorway={resA['md_doorway']:.4f} md_internal={resA['md_internal']:.4f}")

    selB, accepted, baseB = stage_b(P, fps, log, selA, args.budget_b)
    certB = certifier.evaluate(P, selB, **fps)
    resB = topo_stats(P, selB)
    (out / "topological-results.json").write_text(json.dumps({
        "terrain": args.terrain,
        "start": {"cardinality": len(selA), "topology": resA},
        "optimised": {"selection": selB, "cardinality": len(selB), "topology": resB, "certificate": certB},
        "exchanges_accepted": accepted, "budget_b": args.budget_b,
        "md_doorway_improvement": round(resA["md_doorway"] - resB["md_doorway"], 6),
        "md_doorway_improvement_pct": round(100 * (resA["md_doorway"] - resB["md_doorway"]) / resA["md_doorway"], 2),
        "lines_out": sorted(set(selA) - set(selB)), "lines_in": sorted(set(selB) - set(selA)),
        "lines_kept": sorted(set(selA) & set(selB)),
    }, indent=1))
    log(f"stage B cardinality={len(selB)} feasible={certB['feasible']} md_doorway={resB['md_doorway']:.4f} "
        f"md_internal={resB['md_internal']:.4f} improvement={100*(resA['md_doorway']-resB['md_doorway'])/resA['md_doorway']:.2f}%")


if __name__ == "__main__":
    main()
