"""Re-certify every saved final 30-case lexicographic map before plotting.

Reloads each saved final selection from the Phase II result JSON, rebuilds the canonical F1-F5
problem (via resolve30), and re-certifies with certifier.evaluate. Confirms the re-certified
result matches the saved final result (cardinality, F1-F5, winding rank, doorway mean depth).
Writes visual-inspection-verification.json. No optimisation is rerun.
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-visual-inspection-quick-1"
RES = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-lexicographic-reoptimisation-1/results"
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-visual-inspection-quick-1/scripts"))

import rebuild_problem as RB
import certifier
import topological_eval as TE

TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 40, 42, 101, 202]
CASES = [(t, s) for t in TERRAINS for s in SEEDS]


def verify_one(terrain, seed):
    key = f"{terrain}-{seed}"
    saved = json.load(open(RES / f"{key}.json"))
    final_sel = saved["final"]["selection"]
    saved_card = saved["final"]["cardinality"]
    saved_md = saved["final"]["md_doorway"]
    saved_rank = saved["final"]["measured_rank"]
    saved_verdicts = saved["final"]["verdicts"]
    P, fps = RB.build_problem(terrain, seed, saved)
    saved_fps = {"settlement_fp": saved["problem"]["settlement_fp"],
                 "candidate_fp": saved["problem"]["candidate_fp"]}
    cert = certifier.evaluate(P, final_sel, **fps)
    topo = TE.evaluate(P, final_sel)
    checks = {
        "fingerprints_match_saved": fps == saved_fps,
        "cardinality_match": cert["n_selected"] == saved_card == len(set(final_sel)),
        "verdicts_match": cert["verdicts"] == saved_verdicts,
        "feasible": bool(cert["feasible"]),
        "rank_match": cert["measured_winding_rank"] == saved_rank == cert["required_winding_rank"],
        "md_match": abs(topo["md_doorway"] - saved_md) < 1e-12,
        "all_pairs_reachable": topo["md_doorway_unreachable"] == 0,
    }
    ok = all(checks.values())
    return {"terrain": terrain, "seed": seed, "key": key, "replay_ok": ok,
            "saved_cardinality": saved_card, "recertified_cardinality": cert["n_selected"],
            "required_rank": cert["required_winding_rank"], "measured_rank": cert["measured_winding_rank"],
            "saved_md_doorway": saved_md, "recertified_md_doorway": topo["md_doorway"],
            "checks": checks}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", nargs=2, metavar=("TERRAIN", "SEED"))
    args = ap.parse_args()
    out_path = HERE / "visual-inspection-verification.json"
    results = json.load(open(out_path)) if out_path.exists() else {}
    todo = [(args.case[0], int(args.case[1]))] if args.case else CASES
    for (t, s) in todo:
        key = f"{t}-{s}"
        if key in results and results[key].get("replay_ok"):
            continue
        v = verify_one(t, s)
        results[key] = v
        json.dump(results, open(out_path, "w"), indent=1)
        print(f"[verify] {key}: replay_ok={v['replay_ok']} card={v['recertified_cardinality']} "
              f"rank={v['measured_rank']}/{v['required_rank']} md={v['recertified_md_doorway']:.6f}", flush=True)
    print("total verified:", len(results))


if __name__ == "__main__":
    main()
