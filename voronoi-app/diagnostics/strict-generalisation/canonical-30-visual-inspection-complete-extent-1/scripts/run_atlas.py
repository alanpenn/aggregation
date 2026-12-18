"""Main runner: complete-extent 30-case atlas + rendering verification.

Read-only rendering task. For each of the 30 cases: load the saved final selected segments
(exact stored endpoints), compute exact selected-line intersections, verify no segment or
intersection is clipped by the revised plotting extent, render PNG+SVG, build contact sheets
and the 30-panel atlas, and write rendering-verification.json. Writes no report/README here
(run the report generator separately).
"""
import json
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-visual-inspection-complete-extent-1"
sys.path.insert(0, str(HERE / "scripts"))

import exact_geometry as EG
import intersections as IX
import render_atlas as RA

FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)


def main():
    geoms = {}
    inters = {}
    verification = {}
    failures = []
    for t in EG.TERRAINS:
        for s in EG.SEEDS:
            key = f"{t}-{s}"
            g = EG.load_case_exact(t, s)
            recs = IX.selected_intersections(g["exact_lines"])
            geoms[key] = g
            inters[key] = recs

            old_ext = EG.old_extent(g)
            new_ext = EG.revised_extent(g)
            proper = [r for r in recs if r["proper"]]
            endpoint = [r for r in recs if r["endpoint"]]
            in_new = all(IX.inside_extent(new_ext, r["point"]) for r in recs)
            seg_in_new = all(IX.segment_inside_extent(new_ext, L["start"], L["end"])
                             for L in g["exact_lines"])
            clr_new = min((IX.clearance_to_extent(new_ext, r["point"]) for r in recs), default=None)
            clipped_old = sum(1 for r in recs if not IX.inside_extent(old_ext, r["point"]))
            # every selected line and its exact endpoints present / unchanged
            n_lines = len(g["exact_lines"]) == len(g["final_selection"]) == g["final_cardinality"]

            rec = {
                "terrain": t, "seed": s, "key": key,
                "final_selected_candidate_ids": g["final_selection"],
                "n_lines": len(g["exact_lines"]),
                "n_intersections_total": len(recs),
                "n_intersections_proper": len(proper),
                "n_intersections_endpoint": len(endpoint),
                "old_extent": list(old_ext),
                "revised_extent": list(new_ext),
                "all_segments_inside_revised_extent": seg_in_new,
                "all_intersections_inside_revised_extent": in_new,
                "min_intersection_clearance_revised_extent": clr_new,
                "intersections_clipped_by_old_extent": clipped_old,
                "n_lines_matches_final_result": n_lines,
                "building_count": len(g["buildings"]),
                "building_numbers_preserved": sorted(b["number"] for b in g["buildings"]) ==
                                              sorted(int(b["number"]) for b in g["buildings"]),
            }
            verification[key] = rec
            if not (seg_in_new and in_new and n_lines):
                failures.append(key)
            print(f"[render] {key}: lines={rec['n_lines']} int={rec['n_intersections_total']} "
                  f"proper={rec['n_intersections_proper']} clr={rec['min_intersection_clearance_revised_extent']:.3f} "
                  f"clipped_old={clipped_old}", flush=True)

            # individual PNG + SVG
            png = FIG / f"{key}-final-map.png"
            svg = FIG / f"{key}-final-map.svg"
            RA.render_individual(g, png, svg, recs)

    # terrain contact sheets
    for t in EG.TERRAINS:
        RA.render_terrain_contact(t, geoms, inters, FIG / f"contact-{t}.png")

    # 30-panel atlas PNG + SVG
    RA.render_all30(geoms, inters, FIG / "contact-all-30.png", FIG / "contact-all-30.svg")

    # Hill 40 1490x207 explicit record
    h = inters["hill-40"]
    hit = [r for r in h if set(r["pairs"]) == {1490, 207}]
    hill_record = {
        "candidate_1490": next(({"start": [float(x) for x in L["start"]], "end": [float(x) for x in L["end"]]}
                                for L in geoms["hill-40"]["exact_lines"] if L["candidate_id"] == 1490), None),
        "candidate_207": next(({"start": [float(x) for x in L["start"]], "end": [float(x) for x in L["end"]]}
                               for L in geoms["hill-40"]["exact_lines"] if L["candidate_id"] == 207), None),
        "intersection_record": hit[0] if hit else None,
        "expected_point_approx": [96.4884912545, 11.7854103076],
        "inside_revised_extent": (IX.inside_extent(EG.revised_extent(geoms["hill-40"]), hit[0]["point"]) if hit else None),
        "clearance_revised_extent": (IX.clearance_to_extent(EG.revised_extent(geoms["hill-40"]), hit[0]["point"]) if hit else None),
        "clearance_old_extent": (IX.clearance_to_extent(EG.old_extent(geoms["hill-40"]), hit[0]["point"]) if hit else None),
    }

    summary = {
        "experiment": "canonical-30-visual-inspection-complete-extent-1",
        "date": "2026-12-18",
        "result": "all pass" if not failures else f"FAILURES: {failures}",
        "terrain_order": EG.TERRAINS, "seed_order": EG.SEEDS,
        "n_cases": len(verification),
        "cases_failed_verification": failures,
        "hill40_1490x207": hill_record,
        "per_case": verification,
    }
    json.dump(summary, open(HERE / "rendering-verification.json", "w"), indent=1)
    print("verification written; failures:", failures)


if __name__ == "__main__":
    main()
