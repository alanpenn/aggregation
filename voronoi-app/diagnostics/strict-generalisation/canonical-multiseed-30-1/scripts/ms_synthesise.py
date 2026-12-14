"""Build the 30-case synthesis: master CSV, terrain×seed matrices, and summary stats.
Combines the 24 new cases with the frozen six seed-40 references (read-only)."""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
SYN = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/synthesis.json"
TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 42, 101, 202]
SEED40 = ["flat-40", "hill-40", "ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]


def frozen_seed40():
    d = json.loads(SYN.read_text())
    rows = {}
    for t in SEED40:
        if t in d:
            e = d[t]
            rows[t] = {"terrain": t.rsplit("-", 1)[0], "seed": 40, "regions": e["regions"],
                       "candidates": e["candidates"], "rank": e["rank"], "lines": e["compact_lines"],
                       "md_before": e.get("md_before"), "md_after": e.get("md_after"),
                       "feasible": e.get("feasible"), "source": "seed40-reference"}
    return rows


def case(t, s):
    d = BASE / f"{t}-{s}"
    cover = d / "cover-summary.json"
    sel = d / "selection-results.json"
    top = d / "topological-results.json"
    if not (sel.exists() and top.exists()):
        return None
    c = json.loads(cover.read_text()) if cover.exists() else {}
    a = json.loads(sel.read_text()); b = json.loads(top.read_text())
    return {"terrain": t, "seed": s, "regions": a["problem"]["regions"], "candidates": a["problem"]["candidates"],
            "rank": a["problem"]["required_rank"], "lines": b["optimised"]["cardinality"],
            "md_before": b["start"]["topology"]["md_doorway"], "md_after": b["optimised"]["topology"]["md_doorway"],
            "improvement_pct": b.get("md_doorway_improvement_pct"),
            "feasible": b["optimised"]["certificate"]["feasible"],
            "coverage": c.get("coverage"), "source": a["inputs"]["provenance"]["source"]}


def main():
    rows = frozen_seed40()
    missing = []
    for s in SEEDS:
        for t in TERRAINS:
            r = case(t, s)
            if r is None:
                missing.append(f"{t}-{s}"); continue
            rows[f"{t}-{s}"] = r
    # master CSV (sorted terrain, seed)
    order = sorted(rows.values(), key=lambda r: (r["terrain"], r["seed"]))
    with open(BASE / "master-results.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["terrain", "seed", "exact_regions", "candidates", "required_rank", "compact_lines",
                    "lines_per_region", "rank_over_lines", "md_before", "md_after", "improvement_pct",
                    "feasible", "source"])
        for r in order:
            lpr = r["lines"] / r["regions"] if r["regions"] else ""
            rol = r["rank"] / r["lines"] if r["lines"] else ""
            w.writerow([r["terrain"], r["seed"], r["regions"], r["candidates"], r["rank"], r["lines"],
                        round(lpr, 4), round(rol, 4), r.get("md_before"), r.get("md_after"),
                        r.get("improvement_pct"), r.get("feasible"), r.get("source")])
    # terrain x seed matrices
    def matrix(key):
        with open(BASE / f"matrix_{key}.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["terrain"] + SEEDS)
            for t in TERRAINS:
                row = [t]
                for s in SEEDS:
                    r = rows.get(f"{t}-{s}")
                    row.append(r.get(key) if r else "")
                w.writerow(row)
    for k in ("regions", "candidates", "rank", "lines", "md_after", "improvement_pct"):
        matrix(k)
    json.dump({"rows": rows, "missing": missing, "n_cases": len(rows)}, open(BASE / "synthesis.json", "w"), indent=1)
    print(f"cases={len(rows)} missing={len(missing)}")
    if missing:
        print("missing:", missing)


if __name__ == "__main__":
    main()
