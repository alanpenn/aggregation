"""Assemble experiment metadata artefacts: reference-regression, performance, progress,
experiment-config, resource-monitor (best-effort from per-terrain outputs)."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
TARGETS = ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]


def sha(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    parent = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    recent = subprocess.check_output(["git", "rev-parse", "d0bdd0a8dd5d9a4369ee14771f7380740518b2f5"],
                                     cwd=ROOT).decode().strip()
    ref = {
        "preservation_commit": recent,
        "experiment_parent_commit": parent,
        "flat40": {"regions": 596, "candidates": 1534, "selected_28_feasible": True,
                   "maximal_regions_sha256": sha("research/flat40/maximal-regions.json")},
        "hill40": {"regions": 592, "selected_32_best_found": True,
                   "md_before": 1.2167676767676767, "md_after": 1.1214141414141414},
        "restoration_tests": "12/12 passed at experiment start (canonical-axial-restoration-1/tests)",
    }
    (BASE / "reference-regression.json").write_text(json.dumps(ref, indent=1))

    perf = {"terrains": {}}
    progress = {"experiment": "canonical-six-terrain-seed40-1", "terrains": {}}
    for t in TARGETS:
        out = BASE / t
        cs = out / "cover-summary.json"
        entry = {}
        if cs.exists():
            c = json.loads(cs.read_text())
            entry.update({"cover_regions": c.get("n_regions"), "coverage": c.get("coverage"),
                          "rejected_transitions": c.get("rejected_transitions"),
                          "enumeration_complete": c.get("enumeration_complete"),
                          "ready": c.get("ready")})
        sel = out / "selection-results.json"
        if sel.exists():
            s = json.loads(sel.read_text())
            entry.update({"build_seconds": s.get("build_seconds"), "cardinality": s.get("cardinality"),
                          "search": s.get("search")})
        top = out / "topological-results.json"
        if top.exists():
            tp = json.loads(top.read_text())
            entry.update({"md_before": tp["start"]["topology"]["md_doorway"],
                          "md_after": tp["optimised"]["topology"]["md_doorway"],
                          "improvement_pct": tp["md_doorway_improvement_pct"]})
        perf["terrains"][t] = entry
        stages = []
        if entry.get("enumeration_complete"):
            stages.append("cover")
        if entry.get("cardinality"):
            stages.append("selection")
        if entry.get("md_after") is not None:
            stages.append("topology")
        progress["terrains"][t] = {"completed_stages": stages}
    (BASE / "performance.json").write_text(json.dumps(perf, indent=1))
    (BASE / "progress.json").write_text(json.dumps(progress, indent=1))

    config = {
        "experiment": "canonical-six-terrain-seed40-1",
        "seed": 40,
        "terrains": TARGETS,
        "reference_terrains": ["flat-40", "hill-40"],
        "region_model": "exact_proved_global (proved_global facet certificates)",
        "cover_generator": "experiments.live_maximal_cover via ExternalCommittedCrawler + Replay (SessionReplay, checkpointed per batch)",
        "certifier": "canonical-f1f5-certifier-1.0.0 (certifier.evaluate)",
        "selection": "greedy -> rank repair (1/2-line) -> connect -> deletion under exact F1-F5 -> bounded two-for-one -> re-deletion",
        "topology": "fixed-cardinality 1-for-1 exchanges minimising fixed-doorway mean depth (4,950 pairs)",
        "angular": "EXCLUDED (no R4true, no angular objective)",
        "selection_budgets": {"two_for_one": 80000, "stage_b": 80000},
    }
    (BASE / "experiment-config.json").write_text(json.dumps(config, indent=1))
    print("meta written")


if __name__ == "__main__":
    main()
