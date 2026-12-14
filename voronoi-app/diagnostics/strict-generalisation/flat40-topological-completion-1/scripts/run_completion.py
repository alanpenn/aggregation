"""Flat 40 topological completion: measure the frozen 28-line map's topological metrics,
then run the SAME fixed-cardinality topological exchange procedure used for the other
canonical cases, keeping exactly 28 lines. Never alters the frozen 28-line map.

Reuses, unchanged:
  * canonical_axial-restoration-1/scripts/canonical_core_restored.canonical_flat40_problem
  * canonical-six-terrain-seed40-1/scripts/terrain_run.stage_b / topo_stats / deletion_minimal
  * certifier.evaluate (F1-F5), topological_eval (doorway depth convention)
No angular metric is computed."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"
S40 = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
OUT = Path(ROOT) / "diagnostics/strict-generalisation/flat40-topological-completion-1"
sys.path.insert(0, str(REST))
sys.path.insert(0, str(S40))

import canonical_core_restored as core
import certifier
import topological_eval as TE
import terrain_run as TR

BUDGET_B = 80000
REF28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991, 1064,
         1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]


def log(m):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] flat40: {m}"
    print(line, flush=True)
    with open(OUT / "run.log", "a") as f:
        f.write(line + "\n")


def two_for_two_topology(P, fps, sel, log, budget=80000):
    """Bounded same-cardinality 2-for-2 exchanges minimising fixed-doorway mean depth.
    Drop two selected lines, add two unselected; cardinality stays 28; each accepted map is
    checked with the fast F1-F5 gate and, on improvement, the full certifier."""
    import itertools
    feasible, satisfied = TR.fast_feasible(P)
    sel = set(sel)
    cur = TE.evaluate(P, sel)["md_doorway"]
    tested = 0; accepted = []
    cands = sorted(range(len(P.lines)))
    improved = True
    while improved and tested < budget:
        improved = False
        for a, b in itertools.combinations(sorted(sel), 2):
            keep = sel - {a, b}
            outs = [c for c in cands if c not in sel]
            for c, d in itertools.combinations(outs, 2):
                tested += 1
                if tested >= budget:
                    break
                trial = keep | {c, d}
                if P.rank(trial) != P.required:
                    continue
                if not satisfied(trial):
                    continue
                md = TE.evaluate(P, trial)["md_doorway"]
                if md < cur - 1e-12 and feasible(trial):
                    sel = trial; cur = md; improved = True
                    accepted.append({"kind": "two_for_two", "out": [a, b], "in": [c, d], "md": round(md, 6)})
                    log(f"two-for-two accept {a},{b}->{c},{d} md={md:.4f} tested={tested}")
                    break
            if improved or tested >= budget:
                break
    log(f"two-for-two tested={tested} accepted={len(accepted)} md_now={cur:.4f}")
    return sorted(sel), accepted


def extended_stats(P, sel):
    """topo_stats plus every §2/§5 measure."""
    s = TR.topo_stats(P, sel)
    dist = {int(k): v for k, v in s["md_doorway_distribution"].items()}
    pairs = s["md_doorway_pairs"]
    zero = dist.get(0, 0)
    s["zero_depth_pairs"] = zero
    s["zero_depth_proportion"] = zero / pairs if pairs else None
    s["doorway_pair_distribution"] = dist
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P = core.canonical_flat40_problem()
    fps = {"settlement_fp": core.settlement_fingerprint(P),
           "candidate_fp": core.candidate_pool_fingerprint(P)}
    log(f"problem regions={len(P.regions)} candidates={len(P.lines)} doors={len(P.doors)} "
        f"required_rank={P.required} missing={len(P.missing)}")

    # 1) verify frozen 28-line map reproduces + re-certify
    frozen = json.loads((Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/flat40-regression.json").read_text())
    assert sorted(REF28) == sorted(frozen["references"]["recovered_28_ids"]), "28-line ids mismatch"
    base_cert = certifier.evaluate(P, REF28, **fps)
    log(f"frozen 28 re-certified feasible={base_cert['feasible']} verdicts={base_cert['verdicts']} "
        f"rank={base_cert['measured_winding_rank']}/{base_cert['required_winding_rank']}")
    base_top = extended_stats(P, REF28)
    log(f"baseline md_doorway={base_top['md_doorway']:.4f} md_internal={base_top['md_internal']:.4f} "
        f"degree={base_top['mean_axial_degree']:.3f} diam={base_top['graph_diameter']}")

    (OUT / "baseline-topology.json").write_text(json.dumps({
        "selection": REF28, "certificate": base_cert, "topology": base_top,
        "attachment_convention": "door attaches at zero cost to any selected line with positive-interior "
                                 "incidence on an incident region (established cand_doors; 4,950 unordered pairs)",
        "candidate_access_fingerprint": fps,
    }, indent=1))

    # 2) fixed-cardinality optimisation (same procedure/budget; must keep 28 lines)
    log(f"stage B fixed-cardinality optimisation (budget {BUDGET_B})")
    selB, accepted, baseB = TR.stage_b(P, fps, log, REF28, BUDGET_B)
    if len(selB) != 28:
        raise SystemExit(f"stage B changed cardinality to {len(selB)}; aborting (must stay 28)")
    # bounded two-for-two same-cardinality pass (fixed count: drop 2, add 2), from the 1-for-1 optimum
    selB = list(selB)
    selB, accepted2 = two_for_two_topology(P, fps, selB, log, budget=80000)
    accepted = accepted + accepted2
    if len(selB) != 28:
        raise SystemExit(f"two-for-two changed cardinality to {len(selB)}; aborting")
    certB = certifier.evaluate(P, selB, **fps)
    topB = extended_stats(P, selB)
    log(f"optimised md_doorway={topB['md_doorway']:.4f} md_internal={topB['md_internal']:.4f} "
        f"feasible={certB['feasible']} accepted={len(accepted)}")

    # exchange history CSV
    import csv
    with open(OUT / "exchange-history.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["step", "kind", "out_lines", "in_lines", "md_doorway_after", "improvement_vs_base"])
        for k, e in enumerate(accepted, 1):
            w.writerow([k, e.get("kind", "one_for_one"), e["out"], e["in"], e["md"],
                        round(base_top["md_doorway"] - e["md"], 6)])

    # 3) independent replay: rebuild problem, reload selection, re-certify
    P2 = core.canonical_flat40_problem()
    fps2 = {"settlement_fp": core.settlement_fingerprint(P2), "candidate_fp": core.candidate_pool_fingerprint(P2)}
    replay_cert = certifier.evaluate(P2, selB, **fps2)
    topB2 = extended_stats(P2, selB)
    replay_ok = (replay_cert["feasible"] and len(selB) == 28
                 and replay_cert["fingerprints"] == certB["fingerprints"]
                 and abs(topB2["md_doorway"] - topB["md_doorway"]) < 1e-12)
    log(f"replay feasible={replay_cert['feasible']} 28lines={len(selB)==28} "
        f"fp_match={replay_cert['fingerprints']==certB['fingerprints']} md_repro={abs(topB2['md_doorway']-topB['md_doorway'])<1e-12}")

    (OUT / "optimised-selection.json").write_text(json.dumps({
        "selection": selB, "cardinality": len(selB),
        "lines_out": sorted(set(REF28) - set(selB)), "lines_in": sorted(set(selB) - set(REF28)),
        "lines_kept": sorted(set(REF28) & set(selB)),
        "exchanges_accepted": accepted, "budget_b": BUDGET_B,
        "topology": topB, "candidate_access_fingerprint": fps,
    }, indent=1))
    (OUT / "optimised-certificate.json").write_text(json.dumps({
        "certificate": certB, "replay_certificate": replay_cert,
        "replay_ok": replay_ok,
        "replay_checks": {
            "exactly_28_lines": len(selB) == 28,
            "F1_F5": certB["verdicts"],
            "winding_rank": f"{certB['measured_winding_rank']}/{certB['required_winding_rank']}",
            "fingerprints_match": replay_cert["fingerprints"] == certB["fingerprints"],
            "mean_depth_reproduced": abs(topB2["md_doorway"] - topB["md_doorway"]) < 1e-12,
            "selected_candidate_ids": selB,
        },
    }, indent=1))

    # 4) comparison
    improvement = 100 * (base_top["md_doorway"] - topB["md_doorway"]) / base_top["md_doorway"]
    with open(OUT / "topological-comparison.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["measure", "historical_28", "optimised_28"])
        w.writerow(["line_count", 28, 28])
        w.writerow(["F1_F5", "fail" if not base_cert["feasible"] else "pass", "pass" if certB["feasible"] else "fail"])
        w.writerow(["winding_rank", base_cert["measured_winding_rank"], certB["measured_winding_rank"]])
        w.writerow(["doorway_mean_depth", round(base_top["md_doorway"], 6), round(topB["md_doorway"], 6)])
        w.writerow(["internal_axial_mean_depth", round(base_top["md_internal"], 6), round(topB["md_internal"], 6)])
        w.writerow(["mean_axial_degree", round(base_top["mean_axial_degree"], 6), round(topB["mean_axial_degree"], 6)])
        w.writerow(["diameter", base_top["graph_diameter"], topB["graph_diameter"]])
        w.writerow(["max_doorway_pair_depth", base_top["md_doorway_max"], topB["md_doorway_max"]])
        w.writerow(["zero_depth_proportion", round(base_top["zero_depth_proportion"], 6), round(topB["zero_depth_proportion"], 6)])
        w.writerow(["improvement_pct_doorway", "", round(improvement, 3)])

    (OUT / "improvement.json").write_text(json.dumps({
        "md_doorway_before": base_top["md_doorway"], "md_doorway_after": topB["md_doorway"],
        "improvement_pct": round(improvement, 4),
        "locally_stationary": len(accepted) > 0 and accepted[-1]["md"] == topB["md_doorway"],
        "accepted_exchanges": accepted,
        "status": "best-found (bounded one-for-one exchanges; not globally optimal)",
    }, indent=1))
    log(f"DONE improvement={improvement:.3f}%")


if __name__ == "__main__":
    main()
