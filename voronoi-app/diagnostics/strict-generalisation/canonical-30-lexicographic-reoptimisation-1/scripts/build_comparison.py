"""Build canonical-30-lexicographic-comparison.csv and canonical-30-lexicographic-summary.csv
from the per-case Phase II results and the frozen original datasets."""
import csv
import json
import math
import os
import statistics
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-lexicographic-reoptimisation-1"
RESULTS = HERE / "results"
ORIG = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1/master-results.csv"
TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 40, 42, 101, 202]


def load_orig():
    rows = list(csv.DictReader(open(ORIG)))
    return {(r["terrain"], r["seed"]): r for r in rows}


def main():
    orig = load_orig()
    out_rows = []
    for t in TERRAINS:
        for s in SEEDS:
            key = f"{t}-{s}"
            r = json.load(open(RESULTS / f"{key}.json"))
            o = orig.get((t, str(s)), {})
            start_c = r["start"]["cardinality"]
            final_c = r["final"]["cardinality"]
            orig_compact = int(o.get("compact_lines") or 0)
            orig_opt = int(o.get("compact_lines") or 0)  # placeholder; orig opt == compact in master
            # original optimised depth from master if present
            try:
                orig_md = float(o.get("md_after")) if o.get("md_after") not in (None, "") else None
            except ValueError:
                orig_md = None
            # flat-40's original optimised depth was absent from master-results.csv and was
            # supplied later by the Flat 40 supplement; its best optimised map is the completed
            # 28-line reference (start md from this run). Use that as the original optimised md.
            if orig_md is None and t == "flat" and s == 40:
                orig_md = r["start"]["metrics"]["md_doorway"]
            rev_md = r["final"]["md_doorway"]
            abs_red = start_c - final_c
            pct_red = 100.0 * abs_red / start_c if start_c else 0.0
            depth_change = (rev_md - orig_md) if orig_md is not None else None
            depth_pct = (100.0 * depth_change / orig_md) if (orig_md not in (None, 0) and depth_change is not None) else None
            st = r["stats"]
            out_rows.append({
                "terrain": t, "seed": s,
                "exact_maximal_regions": r["problem"]["regions"],
                "candidates": r["problem"]["candidates"],
                "required_winding_rank": r["problem"]["required_rank"],
                "original_compact_line_count": orig_compact,
                "original_optimised_line_count": start_c,
                "revised_line_count": final_c,
                "absolute_line_reduction": abs_red,
                "percentage_line_reduction": round(pct_red, 4),
                "original_optimised_md_doorway": orig_md,
                "revised_md_doorway": rev_md,
                "absolute_depth_change": depth_change,
                "percentage_depth_change": None if depth_pct is None else round(depth_pct, 4),
                "accepted_deletions": st.get("accepted_deletions", 0),
                "accepted_two_for_one": st.get("accepted_two_for_one", 0),
                "accepted_depth_exchange": st.get("accepted_one_for_one", 0),
                "f1_f5_verdict": "PASS" if all(r["final"]["verdicts"].values()) else "FAIL",
                "replay_verdict": "PASS" if r["replay"]["replay_ok"] else "FAIL",
                "search_completeness": ("budget_exhausted" if st.get("budget_exhausted")
                                        else "converged") + f" ({st.get('termination_reason')})",
            })
    comp_path = HERE / "canonical-30-lexicographic-comparison.csv"
    with open(comp_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)

    # summary
    red_cases = [r for r in out_rows if r["absolute_line_reduction"] > 0]
    total_removed = sum(r["absolute_line_reduction"] for r in out_rows)
    pcts = [r["percentage_line_reduction"] for r in out_rows if r["original_optimised_line_count"]]
    depth_changes = [r["absolute_depth_change"] for r in out_rows if r["absolute_depth_change"] is not None]
    improved_depth = sum(1 for d in depth_changes if d < -1e-12)
    worsened_depth = sum(1 for d in depth_changes if d > 1e-12)
    try:
        def corr(xs, ys):
            n = len(xs)
            if n < 2:
                return None
            mx, my = sum(xs) / n, sum(ys) / n
            num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
            dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
            dy = math.sqrt(sum((y - my) ** 2 for y in ys))
            return num / (dx * dy) if dx and dy else None
        corr_rank = corr([r["required_winding_rank"] for r in out_rows],
                         [r["revised_line_count"] for r in out_rows])
        corr_regions = corr([r["exact_maximal_regions"] for r in out_rows],
                            [r["revised_line_count"] for r in out_rows])
    except Exception:
        corr_rank = corr_regions = None
    by_terrain = {}
    for r in out_rows:
        by_terrain.setdefault(r["terrain"], []).append(r["absolute_line_reduction"])
    summary = {
        "n_cases": len(out_rows),
        "cases_with_reduced_cardinality": len(red_cases),
        "total_lines_removed": total_removed,
        "mean_percentage_reduction": round(statistics.mean(pcts), 4) if pcts else None,
        "median_percentage_reduction": round(statistics.median(pcts), 4) if pcts else None,
        "max_reduction": max((r["absolute_line_reduction"] for r in out_rows), default=0),
        "cardinality_improvement_by_terrain": {t: {"total_removed": sum(v),
                                                   "cases_reduced": sum(1 for x in v if x > 0)}
                                               for t, v in by_terrain.items()},
        "mean_depth_change": (round(statistics.mean(depth_changes), 6) if depth_changes else None),
        "cases_depth_improved": improved_depth,
        "cases_depth_worsened": worsened_depth,
        "correlation_required_rank_vs_revised_lines": corr_rank,
        "correlation_regions_vs_revised_lines": corr_regions,
        "correlation_note": "Correlations are descriptive only; not causal relationships.",
    }
    with open(HERE / "canonical-30-lexicographic-summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value"])
        for k, v in summary.items():
            w.writerow([k, json.dumps(v) if isinstance(v, (dict, list)) else v])
    json.dump(summary, open(HERE / "canonical-30-lexicographic-summary.json", "w"), indent=1)
    print("comparison rows:", len(out_rows), "summary:", json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
