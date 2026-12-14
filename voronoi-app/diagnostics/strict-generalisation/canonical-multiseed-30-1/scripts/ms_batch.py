"""Sequential batch driver for the 30-configuration multi-seed study.

Runs, one case at a time (cover enumeration + selection + topology + replay verification),
skipping cases already complete. Resumable: each stage writes its artefacts; re-running picks
up where it left off. Exact-cover enumeration runs one terrain at a time to bound memory.
No commit/push; no angular metric.
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1/scripts"
sys.path.insert(0, str(HERE))

import ms_cover as MC
import ms_select as MS

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 42, 101, 202]


def case_dir(t, s):
    return BASE / f"{t}-{s}"


def cover_done(t, s):
    p = case_dir(t, s) / "cover-summary.json"
    if not p.exists():
        return False
    d = json.loads(p.read_text())
    return d.get("enumeration_complete") and d.get("ready")


def select_done(t, s):
    return (case_dir(t, s) / "topological-results.json").exists()


def replay(t, s):
    import ms_inputs as MI
    import canonical_problem as CP
    import certifier
    case = case_dir(t, s)
    covers = [c for c in case.glob("work/cover/*/cover.json") if json.loads(c.read_text()).get("enumeration_complete")]
    inputs, prov = MI.resolve(t, s, case)
    P = CP.canonical_terrain_problem(f"{t}-{s}", str(covers[0]), inputs)
    fps = {"settlement_fp": MI.settlement_fingerprint(inputs), "candidate_fp": MI.candidate_pool_fingerprint(inputs)}
    out = {}
    for name in ("selection-results.json", "topological-results.json"):
        p = case / name
        if not p.exists():
            continue
        d = json.loads(p.read_text())
        sel = d.get("selection") if name == "selection-results.json" else d["optimised"]["selection"]
        cert = certifier.evaluate(P, sel, **fps)
        saved = d.get("certificate") if name == "selection-results.json" else d["optimised"]["certificate"]
        out[name] = {"replay_feasible": cert["feasible"], "verdicts": cert["verdicts"],
                     "fingerprints_match": cert["fingerprints"] == saved["fingerprints"],
                     "rank": cert["measured_winding_rank"], "required": cert["required_winding_rank"]}
    (case / "replay-verification.json").write_text(json.dumps(out, indent=1))
    return out


def main():
    order = [(t, s) for s in SEEDS for t in TERRAINS]
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    results = []
    for t, s in order:
        label = f"{t}-{s}"
        if only and label not in only:
            continue
        case = case_dir(t, s)
        case.mkdir(parents=True, exist_ok=True)
        entry = {"case": label}
        try:
            if not cover_done(t, s):
                cs = MC.run_case(t, s)
                entry["cover"] = cs
                if not cs["ready"]:
                    entry["status"] = "cover_not_ready"
                    results.append(entry); continue
            entry["cover"] = json.loads((case / "cover-summary.json").read_text())
            if not select_done(t, s):
                entry["select"] = MS.run(t, s)
            entry["replay"] = replay(t, s)
            ok = entry["select"].get("feasible") if "select" in entry else True
            entry["status"] = "complete" if ok else "selection_infeasible"
        except Exception as e:
            entry["status"] = "error"; entry["error"] = repr(e)[:300]
        results.append(entry)
        # progress log
        with open(BASE / "progress.log", "a") as f:
            f.write(json.dumps(entry) + "\n")
        print(json.dumps(entry), flush=True)
    print("BATCH DONE", len(results), "cases", flush=True)


if __name__ == "__main__":
    main()
