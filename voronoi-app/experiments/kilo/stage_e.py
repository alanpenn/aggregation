"""Stage E: accessibility-corrected comparison of the 29-H, 29-S and 31-H maps.

The correction removes every candidate that runs along an exposed occupied
boundary edge (the 387 ring-boundary / boundary-composited supports). Such an
interval is not a maximal limiting interval of open accessible space under the
open-space convention, and its pinhole junction is a non-crossable wall contact.
"""
import json
from collections import Counter

import networkx as nx

from voronoi_app.angular import LineClearance
from voronoi_app.batch_methods import _settlement
from voronoi_app.exact_axial import candidate_graph, closed_routes
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.experimental_visibility import IndexedClearance

from experiments.kilo import _common as C
from experiments.kilo.stage_d import segment_graph

OUT = C.BASE / "open-space-tangent-audit-1"


def topology(inputs, ids, lines, accessible, union, occupied, obstacles, regions, covers):
    chosen = [lines[i] for i in sorted(ids)]
    graph = candidate_graph(chosen)
    relabel = {j: i for j, i in enumerate(sorted(ids))}
    graph = nx.relabel_nodes(graph, relabel)
    comps = nx.number_connected_components(graph)
    cycle = graph.number_of_edges() - graph.number_of_nodes() + comps
    clearance = LineClearance(accessible, union, original_obstacles=occupied.values())
    winding = evaluate_circulation_lines(
        _settlement(inputs)[0], chosen, inputs["topology"]["topology"]["occupied_blocks"], clearance,
    )
    coverage = set().union(*(covers[i] for i in ids)) if ids else set()
    return {
        "lines": len(ids),
        "components": comps,
        "line_graph_cycle_rank": cycle,
        "line_graph_nodes": graph.number_of_nodes(),
        "line_graph_edges": graph.number_of_edges(),
        "occupied_blocks": len([b for b in inputs["topology"]["topology"]["occupied_blocks"]
                                if b["kind"] != "boundary"]),
        "required_winding_rank": winding["required_circulation_rank"],
        "independent_winding_rank": winding["independent_circulation_rank"],
        "winding_ok": winding["circulation_constraints_satisfied"],
        "missing_rings": winding["missing_axial_rings"],
        "regions_covered": len(coverage),
        "regions_total": len(regions),
        "ring_lines_retained": sum(1 for i in ids if any(s.source == "ring-boundary" for s in lines[i].provenance)),
    }


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    pool = C.load_lines()
    lines = pool.candidates
    covers = pool.covers
    stage_a = json.loads((OUT / "stageA.json").read_text())
    composited = {r["id"] for r in stage_a["rows"] if r["tag"] in ("boundary-following", "tangent-bonus-support")}
    from shapely import from_wkb
    regions = {int(i): from_wkb(w) for i, w in inputs["candidates"]["regions_wkb"].items()}
    obstacles = [tuple(p) for p in inputs["candidates"]["obstacle_witnesses"]]

    result = {}
    for label in ("29-H", "29-S", "31-H"):
        ids, _ = C.selected(label)
        ids = set(ids)
        culled = ids - composited
        existing = topology(inputs, ids, lines, accessible, union, occupied, obstacles, regions, covers)
        corrected = topology(inputs, culled, lines, accessible, union, occupied, obstacles, regions, covers)
        # segment-level view
        g_existing = segment_graph(lines, ids)
        g_corrected = segment_graph(lines, culled)
        result[label] = {
            "existing": existing,
            "corrected": corrected,
            "removed_ids": sorted(ids & composited),
            "segment_existing": [nx.number_connected_components(g_existing),
                                 g_existing.number_of_edges() - g_existing.number_of_nodes()
                                 + nx.number_connected_components(g_existing)],
            "segment_corrected": [nx.number_connected_components(g_corrected),
                                  g_corrected.number_of_edges() - g_corrected.number_of_nodes()
                                  + nx.number_connected_components(g_corrected)],
        }
        print(label)
        for k in ("existing", "corrected"):
            t = result[label][k]
            print(f"  {k:10s} lines={t['lines']:2d} comp={t['components']} cycle={t['line_graph_cycle_rank']:2d} "
                  f"winding={t['independent_winding_rank']}/{t['required_winding_rank']} "
                  f"ring_lines={t['ring_lines_retained']} regions={t['regions_covered']}/{t['regions_total']}")
        print("  removed", result[label]["removed_ids"])
    (OUT / "stageE.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
