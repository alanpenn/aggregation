"""Single authoritative F1-F5 canonical certification interface (experimental workspace).

Each verdict F1..F5 is produced from the EXISTING predicates; this module does not
re-implement geometry. It only assembles the five verdicts, fingerprints, rank and
settings into one per-constraint certificate:

  F1 coverage     -> exact_axial.region_coverage  (positive-length interior crossing)
  F2 doorways     -> config_aware_core.visible_doors / cand_doors (positive_interior)
  F3 connectivity -> exact_axial._segment_graph single component
  F4 circulation  -> experimental_circulation_topology.evaluate_circulation_lines (+ CycleSignatures prefilter)
  F5 clearance    -> angular.LineClearance.permits_exact
"""
import json
from hashlib import sha256

import networkx as nx

from voronoi_app.exact_axial import _segment_graph
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines

VALIDATOR_VERSION = "canonical-f1f5-certifier-1.0.0"


def _fp(obj):
    if isinstance(obj, bytes):
        return sha256(obj).hexdigest()
    if isinstance(obj, str):
        return sha256(obj.encode()).hexdigest()
    return sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def _region_fp(regions):
    rows = []
    for k in sorted(regions):
        poly = regions[k]
        rows.append((str(k), poly.wkb_hex))
    return _fp(rows)


def _door_fp(doors):
    rows = [(d.get("open_cell"), d.get("building_cell"), d.get("point")) for d in doors]
    return _fp(rows)


def evaluate(P, sel, *, settlement_fp=None, candidate_fp=None, line_order="ascending"):
    """Return a per-constraint certificate dict for selection `sel` of problem `P`."""
    sel = sorted(int(i) for i in sel)
    lines = [P.lines[i] for i in sel]
    nregions = len(P.regions)
    doors = list(P.doors)

    covered = set().union(*(set(P.cand_regions[i]) for i in sel)) if sel else set()
    uncovered = sorted(set(P.regions) - covered)
    f1 = len(covered) == nregions

    served = set().union(*(set(P.cand_doors[i]) for i in sel)) if sel else set()
    unserved = sorted(set(range(len(doors))) - served)
    f2 = len(served) == len(doors)

    comps = (nx.number_connected_components(_segment_graph(lines))
             if lines else 0)
    f3 = comps == 1

    blocks = list(P.inputs["topology"]["topology"]["occupied_blocks"])
    if lines:
        circ = evaluate_circulation_lines(P.polygons, lines, blocks, P.clear)
        measured_rank = int(circ["independent_circulation_rank"])
        crossing = list(circ["lines_crossing_effective_occupied_space"])
    else:
        measured_rank = 0
        crossing = []
    required_rank = int(P.required)
    f4 = measured_rank == required_rank and not crossing

    offenders = [l.line_id for l in lines if not P.clear.permits_exact(l.start, l.end)]
    f5 = not offenders

    verdicts = {"F1": f1, "F2": f2, "F3": f3, "F4": f4, "F5": f5}
    return {
        "validator_version": VALIDATOR_VERSION,
        "selected_ids": sel,
        "n_selected": len(sel),
        "fingerprints": {
            "settlement_geometry": settlement_fp,
            "candidate_pool": candidate_fp,
            "exact_convex_region_set": _region_fp(P.regions),
            "doorway_set": _door_fp(doors),
        },
        "doorways_total": len(doors),
        "doorways_served": len(served),
        "regions_total": nregions,
        "regions_covered": len(covered),
        "uncovered_regions": uncovered[:50],
        "unserved_doorways": unserved[:50],
        "segment_components": comps,
        "required_winding_rank": required_rank,
        "measured_winding_rank": measured_rank,
        "lines_crossing_occupied": crossing,
        "clearance_offenders": offenders,
        "verdicts": verdicts,
        "feasible": all(verdicts.values()),
        "settings": {
            "coverage_rule": "positive-length interior crossing (exact_axial.region_coverage)",
            "doorway_rule": "positive_interior incidence (config_aware_core.cand_doors)",
            "connectivity_rule": "exact_axial._segment_graph connected",
            "circulation": "evaluate_circulation_lines exact GF(2) winding rank == required",
            "clearance": "LineClearance.permits_exact",
            "rank_prefilter": "dynamic_winding.CycleSignatures (equal to full validator)",
            "line_order": line_order,
        },
    }
