"""Summarise comparable checkpoint timings with explicit unavailable stages."""
import argparse
import csv
from math import log2
from pathlib import Path

from experiments.occupied_vertex_pruning import read


PHASES = (
    "terrain_and_voronoi_grid", "dyad_aggregation", "accessible_space_geometry",
    "physical_faces_and_extension_network", "directed_enumeration_and_journals",
    "exact_polygon_certification_and_overlay",
    "maximal_axial_candidate_generation", "maximal_axial_candidate_clearance",
    "candidate_to_maximal_region_incidence", "complementary_tangent_initial_selection",
    "structural_completion_and_repair", "sheaf_catalogue", "unrestricted_ch_deletion",
    "bounded_exchanges", "final_independent_structural_certification",
)


def report(out):
    first, second = (read(out/str(n)/"measurement-matched-24.json") for n in (100,200))
    downstream_path = out/"100-downstream-reference.json"
    downstream = read(downstream_path)["phases"] if downstream_path.exists() else {}
    rows = []
    def append(name,a,b,scope="matched first checkpoint",timed=False):
        ratio = b/a if a and b is not None else None
        rows.append((name,a,b,ratio,log2(ratio) if timed and ratio else None,scope))
    for k in ("building_faces","extensions","directed_subedges","new_prefixes","certified_maximal",
              "coverage_percent","proposed_transitions"):
        append(k,first[k],second[k])
    for key,value in (("complete_maximal_convex_polygons",596),("maximal_axial_candidates",1534),
                      ("candidate_region_incidences",55757),("final_ch_lines",31),
                      ("complete_directed_prefixes",1515061)):
        append(key,value,None,"archived complete 100-dyad reference")
    for key in PHASES:
        a,b = first["phases"].get(key),second["phases"].get(key)
        if a and b:
            append(key,a["seconds"],b["seconds"],timed=True)
        else:
            append(key,downstream.get(key,{}).get("seconds"),None,
                   "100-dyad replay from verified complete archived cover")
    append("checkpoint_elapsed_seconds",first["total_seconds"],second["total_seconds"],timed=True)
    append("complete_end_to_end_seconds",None,None,"no matched complete measurement")
    append("process_peak_rss_native",max(r["process_peak_rss_native"] for r in first["phases"].values()),
           max(r["process_peak_rss_native"] for r in second["phases"].values()),
           "cumulative process peaks measured at each checkpoint")
    with (out/"comparison.csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(("measure","100_dyads","200_dyads","ratio","doubling_exponent","scope"))
        w.writerows(rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    report(parser.parse_args().output)
