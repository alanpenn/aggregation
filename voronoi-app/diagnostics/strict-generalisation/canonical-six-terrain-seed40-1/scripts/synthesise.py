"""Six-terrain synthesis: master-results.csv, six-terrain-comparison.csv, and the
approximate-vs-canonical comparison table. Flat/Hill read from the preserved restoration."""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
sys.path.insert(0, str(HERE))

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
TARGETS = ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]

# historical approximate-cover figures (from the task brief; non-canonical reference)
APPROX = {
    "ridge-40": {"regions": 255, "lines": 45, "rank": 12},
    "shoulder-40": {"regions": 265, "lines": 32, "rank": 11},
    "converging_valleys-40": {"regions": 205, "lines": 23, "rank": 6},
    "twin_peaks-40": {"regions": 258, "lines": 41, "rank": 10},
}


def load_reference():
    flat = json.loads((REST / "flat40-regression.json").read_text())
    hill_s = json.loads((REST / "hill40-selection-results.json").read_text())
    hill_t = json.loads((REST / "hill40-topological-results.json").read_text())
    return {
        "flat-40": {
            "regions": flat["problem"]["regions"], "candidates": flat["problem"]["candidates"],
            "rank": flat["problem"]["required_rank"], "compact_lines": len(flat["references"]["recovered_28_ids"]),
            "md_before": None, "md_after": None,
            "feasible": flat["certificate_28"]["feasible"],
            "card_status": "certified feasible (19<=N*<=28); not proven minimum",
            "source": "canonical-axial-restoration-1/flat40-regression.json",
        },
        "hill-40": {
            "regions": hill_s["problem"]["regions"], "candidates": hill_s["problem"]["candidates"],
            "rank": hill_s["problem"]["required_rank"], "compact_lines": hill_s["cardinality"],
            "md_before": hill_t["start"]["topology"]["md_doorway"],
            "md_after": hill_t["optimised"]["topology"]["md_doorway"],
            "feasible": hill_s["certificate"]["feasible"],
            "card_status": "best-found; deletion-minimal",
            "source": "canonical-axial-restoration-1/hill40-*.json",
        },
    }


def load_terrain(t):
    out = BASE / t
    s = json.loads((out / "selection-results.json").read_text())
    tp = json.loads((out / "topological-results.json").read_text())
    return {
        "regions": s["problem"]["regions"], "candidates": s["problem"]["candidates"],
        "rank": s["problem"]["required_rank"], "compact_lines": s["cardinality"],
        "md_before": tp["start"]["topology"]["md_doorway"],
        "md_after": tp["optimised"]["topology"]["md_doorway"],
        "feasible": s["certificate"]["feasible"],
        "card_status": ("best-found; deletion-minimal"
                        if s.get("deletion_minimal") else "best-found"),
        "source": f"canonical-six-terrain-seed40-1/{t}/",
        "search": s.get("search", {}),
        "improvement_pct": tp.get("md_doorway_improvement_pct"),
        "topology_after": tp["optimised"]["topology"],
    }


def main():
    data = load_reference()
    for t in TARGETS:
        if (BASE / t / "topological-results.json").exists():
            data[t] = load_terrain(t)
    order = ["flat-40", "hill-40"] + TARGETS

    # master-results.csv (full detail)
    with open(BASE / "master-results.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["terrain", "exact_regions", "candidates", "required_rank", "compact_lines",
                    "lines_per_region", "lines_per_candidate", "rank_over_lines",
                    "md_doorway_before", "md_doorway_after", "improvement_pct", "feasible",
                    "cardinality_status", "source"])
        for t in order:
            if t not in data:
                continue
            d = data[t]
            lpr = d["compact_lines"] / d["regions"] if d["regions"] else ""
            lpc = d["compact_lines"] / d["candidates"] if d["candidates"] else ""
            rol = d["rank"] / d["compact_lines"] if d["compact_lines"] else ""
            imp = d.get("improvement_pct")
            if imp is None and d.get("md_before") and d.get("md_after"):
                imp = round(100 * (d["md_before"] - d["md_after"]) / d["md_before"], 2)
            w.writerow([t, d["regions"], d["candidates"], d["rank"], d["compact_lines"],
                        round(lpr, 4), round(lpc, 4), round(rol, 4),
                        d.get("md_before"), d.get("md_after"), imp, d["feasible"],
                        d["card_status"], d["source"]])

    # six-terrain-comparison.csv (concise per spec table)
    with open(BASE / "six-terrain-comparison.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["terrain", "exact_regions", "candidates", "required_rank", "compact_lines",
                    "optimised_depth", "cardinality_status"])
        for t in order:
            if t not in data:
                continue
            d = data[t]
            w.writerow([t, d["regions"], d["candidates"], d["rank"], d["compact_lines"],
                        d.get("md_after") if d.get("md_after") is not None else "n/a (reference)",
                        d["card_status"]])

    # approximate-vs-canonical comparison
    rows = []
    for t in TARGETS:
        if t not in data:
            continue
        d = data[t]; a = APPROX[t]
        rows.append([t, a["regions"], d["regions"], a["lines"], d["compact_lines"],
                     a["rank"], d["rank"], d.get("md_before"), d.get("md_after"),
                     d.get("improvement_pct")])
    with open(BASE / "approximate-vs-canonical.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["terrain", "approx_regions", "exact_regions", "approx_lines", "canonical_lines",
                    "approx_rank", "canonical_rank", "canonical_md_before", "canonical_md_after",
                    "canonical_improvement_pct"])
        w.writerows(rows)
    (BASE / "synthesis.json").write_text(json.dumps(data, indent=1, default=str))
    print("wrote master-results.csv, six-terrain-comparison.csv, approximate-vs-canonical.csv")
    for t in order:
        if t in data:
            d = data[t]
            print(f"  {t:22s} regions={d['regions']:4d} lines={d['compact_lines']:3d} rank={d['rank']:3d} "
                  f"md={d.get('md_after')}")


if __name__ == "__main__":
    main()
