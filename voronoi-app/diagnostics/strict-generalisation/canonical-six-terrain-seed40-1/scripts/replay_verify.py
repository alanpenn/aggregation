"""Phase G -- independent replay: reload a saved selection from disk and certify it from
scratch with the full canonical certifier (never relying on in-memory search state)."""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
sys.path.insert(0, str(HERE))

import canonical_problem as CP
import certifier
import terrain_inputs as TI

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
TARGETS = ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]


def replay(terrain):
    out = BASE / terrain
    inputs, prov = TI.load_terrain(terrain)
    cover_path = list((out / "work" / "cover").glob("*/cover.json"))[0]
    P = CP.canonical_terrain_problem(terrain, str(cover_path), inputs)
    fps = {"settlement_fp": TI.settlement_fingerprint(inputs),
           "candidate_fp": TI.candidate_pool_fingerprint(inputs)}
    results = {}
    for name in ("selection-results.json", "topological-results.json"):
        p = out / name
        if not p.exists():
            continue
        data = json.loads(p.read_text())
        sel = data.get("selection") if name == "selection-results.json" else data["optimised"]["selection"]
        cert = certifier.evaluate(P, sel, **fps)
        # fingerprint of reloaded problem must match the saved certificate
        saved = data.get("certificate") if name == "selection-results.json" else data["optimised"]["certificate"]
        results[name] = {
            "terrain": terrain, "source": name, "selected_ids": sorted(sel),
            "replay_feasible": cert["feasible"], "replay_verdicts": cert["verdicts"],
            "replay_required_rank": cert["required_winding_rank"],
            "replay_measured_rank": cert["measured_winding_rank"],
            "fingerprints_match": cert["fingerprints"] == saved["fingerprints"],
            "region_fp_match": cert["fingerprints"]["exact_convex_region_set"] == saved["fingerprints"]["exact_convex_region_set"],
            "candidate_fp_match": cert["fingerprints"]["candidate_pool"] == fps["candidate_fp"],
            "same_selection_count": len(cert["selected_ids"]) == len(saved["selected_ids"]),
        }
    result_path = out / "replay-verification.json"
    result_path.write_text(json.dumps(results, indent=1))
    return results


def main():
    which = sys.argv[1:] or TARGETS
    allok = True
    for t in which:
        try:
            r = replay(t)
        except Exception as e:
            print(f"{t}: ERROR {e}"); allok = False; continue
        for name, rec in r.items():
            ok = rec["replay_feasible"] and rec["fingerprints_match"]
            allok &= ok
            print(f"{t}/{name}: feasible={rec['replay_feasible']} verdicts={rec['replay_verdicts']} "
                  f"fp_match={rec['fingerprints_match']} rank={rec['replay_measured_rank']}/{rec['replay_required_rank']}")
    print("ALL REPLAY OK" if allok else "REPLAY FAILURES")


if __name__ == "__main__":
    main()
