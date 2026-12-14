"""Per-case Stage B/C selection + replay for any (terrain, seed).

Reuses the EXACT Stage-A/B search primitives from the frozen seed-40 experiment
(canonical-six-terrain-seed40-1/scripts/terrain_run.py) unchanged; only the case resolution,
problem construction and output paths differ. No angular metric is computed."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1/scripts"
S40 = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(S40))

import ms_inputs as MI
import canonical_problem as CP            # copied from seed-40 (identical)
import certifier
import topological_eval as TE
import terrain_run as TR                    # frozen seed-40 search primitives

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"


_FROZEN_RANK_REPAIR = TR.rank_repair

def _close_disconnection(P, sel, log):
    """Bridge disconnected selected components by adding the shortest path (in the full
    candidate intersection graph) between them, repeated until one component."""
    import networkx as nx
    sel = set(sel)
    while nx.number_connected_components(P.graph.subgraph(sorted(sel))) > 1:
        comps = [set(c) for c in nx.connected_components(P.graph.subgraph(sorted(sel)))]
        best_path = None
        for ci in range(len(comps)):
            for cj in range(ci + 1, len(comps)):
                a = next(iter(comps[ci])); b = next(iter(comps[cj]))
                try:
                    path = nx.shortest_path(P.graph, a, b)
                except nx.NetworkXNoPath:
                    continue
                if best_path is None or len(path) < len(best_path):
                    best_path = path
        if not best_path:
            log("disconnection NOT closable: pool graph disconnected"); break
        added = [n for n in best_path if n not in sel]
        sel.update(added)
        log(f"F3 repair added bridge path {added}")
    return sel


def _close_missing_ring(P, sel, log, pair_limit=60000, triple_limit=150000):
    """Add the smallest single line (then pair, then triple) that lifts the exact GF(2)
    winding rank to `required`. Returns the enlarged set (deletion happens by the caller)."""
    import itertools
    if P.rank(sel) >= P.required:
        return sel
    cands = [i for i in range(len(P.lines)) if i not in sel]
    # rank each single candidate; a closing pair almost always draws both members from the
    # set of candidates that individually raise (or keep) rank -- search that reduced set first
    base = P.rank(sel)
    gains = {}
    for c in cands:
        rr = P.rank(sel | {c})
        gains[c] = rr
        if rr >= P.required:
            sel.add(c); log(f"ring closed by single {c}"); return sel
    # priority pool: every candidate, but ordered by single-line gain (descending)
    prio = sorted(cands, key=lambda c: -gains[c])
    # exhaustive pairs over the top-priority pool first
    top = prio[:400]
    best = None; br = base
    for a, b in itertools.combinations(top, 2):
        rr = P.rank(sel | {a, b})
        if rr > br:
            br = rr; best = (a, b)
        if rr >= P.required:
            sel.update((a, b)); log(f"ring closed by pair {(a, b)}"); return sel
    tries = 0
    for a, b in itertools.combinations(cands, 2):
        tries += 1
        if tries > pair_limit:
            break
        rr = P.rank(sel | {a, b})
        if rr > br:
            br = rr; best = (a, b)
        if rr >= P.required:
            sel.update((a, b)); log(f"ring closed by pair {(a, b)}"); return sel
    if best is not None:
        sel.update(best)
        if P.rank(sel) >= P.required:
            log(f"ring closed by best pair {best}"); return sel
    tries = 0
    for combo in itertools.combinations(cands, 3):
        tries += 1
        if tries > triple_limit:
            break
        if P.rank(sel | set(combo)) >= P.required:
            sel.update(combo); log(f"ring closed by triple {combo}"); return sel
    log(f"ring NOT closed (rank {P.rank(sel)}/{P.required})")
    return sel


def enhanced_rank_repair(P, sel, log, pair_limit=4000, triple_limit=20000):
    """The frozen rank repair, extended when it stalls short of `required`:
    retry pairs with a larger budget, then bounded 3-line additions, choosing the smallest
    addition that closes the remaining winding class. Same exact P.rank throughout."""
    import itertools
    sel = set(sel)
    sel = _FROZEN_RANK_REPAIR(P, sel, log, pair_limit=pair_limit)
    r = P.rank(sel)
    if r >= P.required:
        return sel
    cands = [i for i in range(len(P.lines)) if i not in sel]
    # 1) larger pair retry
    pr = r; pair = None; tries = 0
    for a, b in itertools.combinations(cands, 2):
        tries += 1
        if tries > pair_limit * 4:
            break
        rr = P.rank(sel | {a, b})
        if rr > pr:
            pr = rr; pair = (a, b)
        if rr >= P.required:
            break
    if pair is not None and pr > r:
        sel.update(pair); r = pr
        if log: log(f"extended pair repair add {pair} rank={r}/{P.required}")
    if r >= P.required:
        return sel
    # 2) bounded 3-line additions
    pr = r; trip = None; tries = 0
    for combo in itertools.combinations(cands, 3):
        tries += 1
        if tries > triple_limit:
            break
        rr = P.rank(sel | set(combo))
        if rr > pr:
            pr = rr; trip = combo
        if rr >= P.required:
            break
    if trip is not None:
        sel.update(trip); r = pr
        if log: log(f"triple repair add {trip} rank={r}/{P.required}")
    return sel


def run(terrain, seed, budget_2for1=80000, budget_b=80000):
    case = BASE / f"{terrain}-{seed}"
    case.mkdir(parents=True, exist_ok=True)

    def log(m):
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {terrain}-{seed}: {m}"
        print(line, flush=True)
        with open(case / "run.log", "a") as f:
            f.write(line + "\n")

    covers = [c for c in case.glob("work/cover/*/cover.json")
              if json.loads(c.read_text()).get("enumeration_complete")]
    if not covers:
        raise SystemExit(f"{terrain}-{seed}: no complete cover")
    cover = json.loads(covers[0].read_text())
    if not cover.get("ready"):
        raise SystemExit(f"{terrain}-{seed}: cover not ready")
    inputs, prov = MI.resolve(terrain, seed, case)
    t0 = time.time()
    P = CP.canonical_terrain_problem(f"{terrain}-{seed}", str(covers[0]), inputs)
    build_s = round(time.time() - t0, 1)
    fps = {"settlement_fp": MI.settlement_fingerprint(inputs),
           "candidate_fp": MI.candidate_pool_fingerprint(inputs)}
    log(f"problem regions={len(P.regions)} candidates={len(P.lines)} doors={len(P.doors)} "
        f"required_rank={P.required} missing={len(P.missing)} build={build_s}s source={prov['source']}")

    # use the enhanced repair (superset of the frozen repair) so a stalled rank can be closed
    _orig = TR.rank_repair
    TR.rank_repair = lambda P_, sel_, log_=None, pair_limit=4000: enhanced_rank_repair(P_, sel_, log_, pair_limit)
    try:
        selA, certA, searchA = TR.stage_a(P, fps, log, budget_2for1)
    finally:
        TR.rank_repair = _orig
    # If Stage A is feasible on F1,F2,F3,F5 but fails only F4 (a missing independent ring),
    # close the ring explicitly: add the smallest single/pair that reaches required rank,
    # then delete redundancy under full F1-F5.
    if (not certA["feasible"] and certA["verdicts"]["F3"] is False
            and all(v for k, v in certA["verdicts"].items() if k != "F3")):
        log(f"F3 repair: {certA['segment_components']} components, bridging via pool graph")
        selA = _close_disconnection(P, set(selA), log)
        feasible, satisfied = TR.fast_feasible(P)
        selA, _ = TR.delete(P, log, feasible, satisfied, selA)
        selA = sorted(selA)
        certA = certifier.evaluate(P, selA, **fps)
    if (not certA["feasible"] and certA["verdicts"]["F4"] is False
            and all(v for k, v in certA["verdicts"].items() if k != "F4")):
        log(f"F4 repair: rank {P.rank(selA)}/{P.required}, seeking ring closure")
        selA = _close_missing_ring(P, set(selA), log)
        feasible, satisfied = TR.fast_feasible(P)
        selA, _ = TR.delete(P, log, feasible, satisfied, selA)
        selA = sorted(selA)
        certA = certifier.evaluate(P, selA, **fps)
    resA = TR.topo_stats(P, selA)
    dm, dm_fails = TR.deletion_minimal(P, fps, selA)
    (case / "selection-results.json").write_text(json.dumps({
        "terrain": terrain, "seed": seed, "stage": "A",
        "inputs": {"cover_key": covers[0].parent.name, "provenance": prov},
        "problem": {"regions": len(P.regions), "candidates": len(P.lines), "doors": len(P.doors),
                    "required_rank": P.required, "missing_regions": len(P.missing)},
        "fps": fps, "selection": selA, "cardinality": len(selA), "search": searchA,
        "budgets": {"two_for_one": budget_2for1}, "deletion_minimal": dm,
        "deletion_minimal_failures": dm_fails, "certificate": certA, "topology": resA,
        "optimality": "best-found (deletion-minimal; bounded two-for-one). No global lower bound certified.",
        "build_seconds": build_s,
    }, indent=1))

    selB, accepted, baseB = TR.stage_b(P, fps, log, selA, budget_b)
    certB = certifier.evaluate(P, selB, **fps)
    resB = TR.topo_stats(P, selB)
    (case / "topological-results.json").write_text(json.dumps({
        "terrain": terrain, "seed": seed,
        "start": {"cardinality": len(selA), "topology": resA},
        "optimised": {"selection": selB, "cardinality": len(selB), "topology": resB, "certificate": certB},
        "exchanges_accepted": accepted, "budget_b": budget_b,
        "md_doorway_improvement": round(resA["md_doorway"] - resB["md_doorway"], 6),
        "md_doorway_improvement_pct": round(100 * (resA["md_doorway"] - resB["md_doorway"]) / resA["md_doorway"], 2),
        "lines_out": sorted(set(selA) - set(selB)), "lines_in": sorted(set(selB) - set(selA)),
        "lines_kept": sorted(set(selA) & set(selB)),
    }, indent=1))
    log(f"stage A lines={len(selA)} feasible={certA['feasible']}; stage B lines={len(selB)} "
        f"feasible={certB['feasible']} md {resA['md_doorway']:.4f}->{resB['md_doorway']:.4f}")
    return {"terrain": terrain, "seed": seed, "regions": len(P.regions), "candidates": len(P.lines),
            "rank": P.required, "lines": len(selB), "md": resB["md_doorway"], "feasible": certB["feasible"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("terrain"); ap.add_argument("seed", type=int)
    ap.add_argument("--budget-2for1", type=int, default=80000)
    ap.add_argument("--budget-b", type=int, default=80000)
    a = ap.parse_args()
    print(json.dumps(run(a.terrain, a.seed, a.budget_2for1, a.budget_b), indent=1))
