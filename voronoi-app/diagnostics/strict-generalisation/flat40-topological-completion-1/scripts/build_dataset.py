"""Build the separately versioned completed-topology 30-case dataset. Does NOT overwrite
the original master-results.csv, the frozen seed-40 manifest, or any frozen record. Adds only
the Flat 40 topological measurements (post hoc completion)."""
import csv
import json
import os
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
OUT = Path(ROOT) / "diagnostics/strict-generalisation/flat40-topological-completion-1"
MS = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"


def main():
    master = list(csv.DictReader(open(MS / "master-results.csv")))
    base = json.loads((OUT / "baseline-topology.json").read_text())
    opt = json.loads((OUT / "optimised-selection.json").read_text())
    imp = json.loads((OUT / "improvement.json").read_text())

    fields = ["terrain", "seed", "exact_regions", "candidates", "required_rank", "compact_lines",
              "lines_per_region", "rank_over_lines", "md_before", "md_after", "improvement_pct",
              "feasible", "source", "topology_status"]
    rows = []
    changed_others = []
    for r in master:
        r = dict(r)
        if r["terrain"] == "flat" and r["seed"] == "40":
            orig = (r["md_before"], r["md_after"], r["improvement_pct"])
            r["md_before"] = round(base["topology"]["md_doorway"], 6)
            r["md_after"] = round(opt["topology"]["md_doorway"], 6)
            r["improvement_pct"] = round(imp["improvement_pct"], 3)
            r["topology_status"] = "post-hoc-completed (flat40-topological-completion-1)"
            if orig != ("None", "None", "") and orig != (str(r["md_before"]), str(r["md_after"]), str(r["improvement_pct"])):
                changed_others.append(("flat-40", orig))
        else:
            r["topology_status"] = "unchanged-from-canonical-multiseed-30-1"
        rows.append(r)

    with open(OUT / "canonical-30-completed-topology.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader(); w.writerows(rows)

    # verify other 29 unchanged (byte-equal values)
    orig_by = {f"{r['terrain']}-{r['seed']}": r for r in master}
    unchanged = []
    for r in rows:
        k = f"{r['terrain']}-{r['seed']}"
        if k == "flat-40":
            continue
        o = orig_by[k]
        same = all(r[c] == o[c] for c in o)
        unchanged.append((k, same))

    # descriptive statistics over the now-complete 30 cases
    def fnum(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None
    md_after = [fnum(r["md_after"]) for r in rows if fnum(r["md_after"]) is not None]
    md_before = [fnum(r["md_before"]) for r in rows if fnum(r["md_before"]) is not None]
    imp_vals = [fnum(r["improvement_pct"]) for r in rows if fnum(r["improvement_pct"]) is not None]
    stats = {
        "n_cases": len(rows),
        "md_after": {"mean": sum(md_after) / len(md_after), "min": min(md_after), "max": max(md_after), "n": len(md_after)},
        "md_before": {"mean": sum(md_before) / len(md_before), "min": min(md_before), "max": max(md_before), "n": len(md_before)},
        "improvement_pct": {"mean": sum(imp_vals) / len(imp_vals), "min": min(imp_vals), "max": max(imp_vals), "n": len(imp_vals)},
    }
    prov = {
        "dataset": "canonical-30-completed-topology",
        "version": "1.0.0",
        "created": "2026-12-14",
        "derived_from": "diagnostics/strict-generalisation/canonical-multiseed-30-1/master-results.csv (frozen, unchanged)",
        "frozen_seed40_manifest": "canonical-six-terrain-seed40-2026-12-12/canonical-six-terrain-seed40-1/canonical-seed40-reference-manifest.json (unchanged)",
        "change": "Flat 40 topological mean depths and improvement filled from flat40-topological-completion-1 (post hoc completion). All other 29 cases byte-identical.",
        "flat40": {
            "md_before": round(base["topology"]["md_doorway"], 6),
            "md_after": round(opt["topology"]["md_doorway"], 6),
            "improvement_pct": round(imp["improvement_pct"], 3),
            "compact_lines": 28, "optimised_lines": 28,
            "selector": "frozen seed-40 Stage-B one-for-one (+ bounded two-for-two; none accepted), same protocol/budget (80000) as other canonical cases",
            "evaluator": "topological_eval (fixed-doorway over 4,950 pairs) + certifier.evaluate F1-F5",
            "evaluator_version": "same module as canonical-multiseed-30-1 (no separate version)",
            "disclosure": "Flat 40 uses the SAME selector and topological evaluator version as the other canonical cases; depths were simply absent from the frozen seed-40 reference and are completed here.",
        },
        "other_29_unchanged": all(s for _, s in unchanged),
        "other_29_check": [k for k, s in unchanged if not s],
        "statistics": stats,
        "note": "Do not treat flat-40 as a different selector/evaluator; it is the same protocol. Frozen seed-40 certificate and manifest are untouched.",
    }
    (OUT / "flat40-completion-provenance.json").write_text(json.dumps(prov, indent=1))
    print("other_29_unchanged:", prov["other_29_unchanged"])
    print("stats:", json.dumps(stats["md_after"]), "imp mean", round(stats["improvement_pct"]["mean"], 2))


if __name__ == "__main__":
    main()
