"""Phase II: reprocess all 30 canonical configurations with the lexicographic optimiser.

Deterministic queue; resumable per-case checkpoints; consistent optimiser/config/budgets across
all 30 cases. Saves per-case results with full precision plus canonical metrics and a
performance record. Does NOT modify any frozen dataset.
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
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-lexicographic-reoptimisation-1"
sys.path.insert(0, str(HERE / "scripts"))

import resolve30 as R
import certifier
import topological_eval as TE
from canonical_lexicographic_optimizer import LexicographicOptimizer

RESULTS = HERE / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

# Unified budgets/config across all 30 (same revised optimiser, same neighbourhoods).
BUDGET_TWO_FOR_ONE = 80000
BUDGET_ONE_FOR_ONE = 80000
MAX_ROUNDS = 100


def topo_metrics(P, sel):
    """All required canonical metrics at full precision."""
    import networkx as nx
    sel = set(sel)
    md = TE.evaluate(P, sel)
    adj = TE.axial_adjacency(P, sel)
    degs = [len(adj[i]) for i in sel]
    sub = P.graph.subgraph(sorted(sel))
    comps = nx.number_connected_components(sub)
    diam = 0
    for s_ in sel:
        d = nx.single_source_shortest_path_length(sub, s_)
        diam = max(diam, max(d.values()))
    dist = md["md_doorway_distribution"]
    zero = dist.get(0, dist.get("0", 0))
    return {
        "selected_line_count": len(sel),
        "md_doorway": md["md_doorway"],
        "md_internal": md["md_internal"],
        "mean_axial_degree": sum(degs) / len(degs) if degs else 0.0,
        "graph_diameter": diam,
        "components": comps,
        "md_doorway_max": md["md_doorway_max"],
        "md_doorway_pairs": md["md_doorway_pairs"],
        "md_doorway_unreachable": md["md_doorway_unreachable"],
        "zero_depth_pairs": zero,
        "zero_depth_proportion": (zero / md["md_doorway_pairs"]) if md["md_doorway_pairs"] else None,
        "doorway_pair_distribution": {str(k): v for k, v in dist.items()},
    }


def run_case(terrain, seed, budget_two_for_one=BUDGET_TWO_FOR_ONE, budget_one_for_one=BUDGET_ONE_FOR_ONE):
    key = f"{terrain}-{seed}"
    out_path = RESULTS / f"{key}.json"
    if out_path.exists():
        return json.load(open(out_path))
    t0 = time.time()
    P, fps, start_sel, meta = R.resolve_case(terrain, seed)
    cert0 = certifier.evaluate(P, sorted(start_sel), **fps)
    met0 = topo_metrics(P, sorted(start_sel))
    if not cert0["feasible"]:
        raise SystemExit(f"{key}: start selection not F1-F5 feasible")
    opt = LexicographicOptimizer(P, fps, certifier, TE,
                                 budget_two_for_one=budget_two_for_one,
                                 budget_one_for_one=budget_one_for_one,
                                 max_rounds=MAX_ROUNDS)
    res = opt.optimise(set(start_sel))
    final_sel = res["selection"]
    cert1 = res["certificate"]
    met1 = topo_metrics(P, final_sel)
    # independent replay: fresh problem build + re-certify
    P2, fps2, _, _ = R.resolve_case(terrain, seed)
    cert_r = certifier.evaluate(P2, final_sel, **fps2)
    replay_ok = bool(cert_r["feasible"] and cert_r["measured_winding_rank"] == P2.required
                     and cert_r["fingerprints"] == cert1["fingerprints"])
    peak_rss = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 0)
    out = {
        "terrain": terrain, "seed": seed, "key": key,
        "algorithm_version": res["algorithm_version"],
        "config": res["config"],
        "problem": {"regions": len(P.regions), "candidates": len(P.lines), "doorways": len(P.doors),
                    "required_rank": P.required, "settlement_fp": fps["settlement_fp"],
                    "candidate_fp": fps["candidate_fp"]},
        "provenance": meta,
        "start": {"selection": sorted(start_sel), "cardinality": len(set(start_sel)),
                  "feasible": cert0["feasible"], "measured_rank": cert0["measured_winding_rank"],
                  "certificate": cert0, "metrics": met0},
        "final": {"selection": final_sel, "cardinality": res["final_cardinality"],
                  "md_doorway": res["final_md_doorway"], "certificate": cert1,
                  "verdicts": cert1["verdicts"], "measured_rank": cert1["measured_winding_rank"],
                  "required_rank": cert1["required_winding_rank"], "metrics": met1},
        "history": res["history"],
        "stats": res["stats"],
        "replay": {"feasible": cert_r["feasible"],
                   "measured_rank": cert_r["measured_winding_rank"],
                   "fingerprints_match": cert_r["fingerprints"] == cert1["fingerprints"],
                   "replay_ok": replay_ok},
        "performance": {"runtime_seconds": round(time.time() - t0, 1), "peak_rss_mib": peak_rss},
    }
    json.dump(out, open(out_path, "w"), indent=1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", nargs=2, metavar=("TERRAIN", "SEED"))
    ap.add_argument("--budget-two-for-one", type=int, default=BUDGET_TWO_FOR_ONE)
    ap.add_argument("--budget-one-for-one", type=int, default=BUDGET_ONE_FOR_ONE)
    args = ap.parse_args()
    todo = [(args.case[0], int(args.case[1]))] if args.case else R.ALL_CASES
    for (t, s) in todo:
        key = f"{t}-{s}"
        p = RESULTS / f"{key}.json"
        if p.exists():
            print(f"[skip] {key} already done", flush=True)
            continue
        print(f"[run] {key} ...", flush=True)
        out = run_case(t, s, args.budget_two_for_one, args.budget_one_for_one)
        print(f"[done] {key}: {out['start']['cardinality']}->{out['final']['cardinality']} lines, "
              f"md {out['start']['metrics']['md_doorway']:.4f}->{out['final']['md_doorway']:.4f}, "
              f"feasible={out['final']['verdicts']}, replay={out['replay']['replay_ok']}, "
              f"time={out['performance']['runtime_seconds']}s", flush=True)


if __name__ == "__main__":
    main()
