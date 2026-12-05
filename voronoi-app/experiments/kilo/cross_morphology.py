"""Cross-morphology configurational invariance.

For each of the 24 certified extended-terrain cases, load settlement/topology/candidates
and the certified reduced maps, build conventional axial graphs, compute doorway visibility,
doorway-depth matrices, and measure invariance across the certified map variants.
Independent of Flat 40's 24-hole / 596-region assumptions: holes, regions, doors all
derived from each case's own topology/candidates records.
"""
import json
import os
from collections import Counter
from itertools import combinations

import networkx as nx
import numpy as np
from shapely import from_wkb
from shapely.ops import unary_union

from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.exact_axial import candidate_graph, _bounds
from voronoi_app.exact_enumeration import exact_pool_from_dict
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.region_incidence_angular import halfplanes, positive_interior
from experiments.kilo.invariance_common import mean_depths, inverse_md, conventional_integration, choice, depth_matrix_from_sets

D = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data/strict-generalisation/extended-terrain-1")
OUT = "diagnostics/strict-generalisation/axial-cross-morphology-1/"


def load_case(name):
    c = json.load(open(f"{D}/cases/{name}.json"))
    st = {k: v["record"] for k, v in c["stages"].items() if v.get("status") == "successful"}
    settlement = json.load(open(f"{D}/records/{st['settlement']}/output.json"))
    topology = json.load(open(f"{D}/records/{st['topology']}/output.json"))
    candidates = json.load(open(f"{D}/records/{st['candidates']}/output.json"))
    analysis = json.load(open(f"{D}/records/{st['analysis']}/output.json"))
    return c, settlement, topology, candidates, analysis


def domain_of(settlement, topology):
    polygons = {int(i): from_wkb(p) for i, p in settlement["polygons_wkb"].items()}
    tk = topology["topology"]
    opened = {i: polygons[i] for i in tk["main_open_cells"]}
    occupied = {i: polygons[i] for i in tk["effective_occupied_cells"]}
    accessible = from_wkb(topology["accessible_wkb"])
    occupied_union = from_wkb(topology["occupied_wkb"])
    return polygons, opened, occupied, accessible, occupied_union


def door_points(settlement, polygons, opened, accessibility):
    idx = IndexedClearance(accessibility)
    doors, _ = extract_doors({"settlement": settlement}, idx, set(opened), polygons)
    return [(_exact_point((_F(d["point"][0]), _F(d["point"][1]))), d) for d in doors]


def _F(x):
    from fractions import Fraction
    return Fraction(x)


def visible_sets(doors, lines, planes_by_region, inc_regions):
    """For each door, the set of local line indices positively traversing an incident region."""
    out = []
    for p, d in doors:
        inc = inc_regions(p)
        s = [li for li, line in enumerate(lines)
             if any(positive_interior(line.start, line.end, planes_by_region[k]) for k in inc)]
        out.append(s)
    return out


def analyse_case(name):
    c, settlement, topology, candidates, analysis = load_case(name)
    polygons, opened, occupied, accessible, occ_union = domain_of(settlement, topology)
    pool = exact_pool_from_dict(candidates["pool"])
    lines_all = pool.candidates
    regions = {int(i): from_wkb(p) for i, p in candidates["regions_wkb"].items()}
    keys = list(regions)
    # convex planes per region (exact ring)
    planes = {}
    for k, poly in regions.items():
        pts = [(_F(x), _F(y)) for x, y in poly.exterior.coords]
        if pts[0] != pts[-1]:
            pts = pts + [pts[0]]
        planes[k] = halfplanes(pts)
    clearance = LineClearance(accessible, occ_union, original_obstacles=occupied.values())
    idx = IndexedClearance(clearance)
    doors, _ = extract_doors({"settlement": settlement}, idx, set(opened), polygons)
    doorpts = [(_exact_point((_F(d["point"][0]), _F(d["point"][1]))), d) for d in doors]
    # incident regions per door (cache)
    from shapely.geometry import Polygon
    from shapely.strtree import STRtree
    polys = [regions[k] for k in keys]
    tree = STRtree(polys)

    def inc_regions(p):
        cand = [int(j) for j in tree.query(_outward_bounds(p, p))]
        return [keys[j] for j in cand if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in planes[keys[j]])]

    results = {}
    maps = analysis["maps"]
    for mname, mv in maps.items():
        ids = sorted(mv["line_ids"])
        if len(ids) > 200:
            continue  # skip full_pool (too big for pairwise depth)
        lines = [lines_all[i] for i in ids]
        g = candidate_graph(lines)
        md = mean_depths(g)
        ra, rra, integ = conventional_integration(md)
        btw_n, btw_raw = choice(g)
        vis = visible_sets(doorpts, lines, planes, inc_regions)
        M = depth_matrix_from_sets(g, vis, len(vis))
        results[mname] = {"ids": ids, "n": g.number_of_nodes(), "edges": g.number_of_edges(),
                          "global_md": float(np.mean(list(md.values()))),
                          "mean_integration_RRA": float(np.mean(list(integ.values()))),
                          "mean_choice": float(np.mean(list(btw_n.values()))),
                          "max_choice": float(np.max(list(btw_n.values()))),
                          "total_length": float(sum(float(l.length) for l in lines)),
                          "doorway_M": M}
    # invariance across the (reduced) map variants
    keys_m = list(results)
    mats = {}
    for mname in keys_m:
        M = results[mname]["doorway_M"]
        mats.setdefault(tuple(tuple(r) for r in M), []).append(mname)
    gm = [results[m]["global_md"] for m in keys_m]
    mc = [results[m]["max_choice"] for m in keys_m]
    inv = {"n_maps": len(keys_m), "map_names": keys_m,
           "n_distinct_doorway_matrices": len(mats),
           "largest_class": max((len(v) for v in mats.values()), default=0),
           "global_md_range": [min(gm), max(gm)], "global_md_std": float(np.std(gm)),
           "max_choice_range": [min(mc), max(mc)], "max_choice_std": float(np.std(mc)),
           "per_map": {m: {k: results[m][k] for k in ("n", "edges", "global_md", "mean_integration_RRA",
                                                       "mean_choice", "max_choice", "total_length")}
                       for m in keys_m}}
    return {"name": name, "config": c.get("configuration"), "holes": analysis.get("accessible_holes"),
            "regions": analysis.get("regions"), "candidates": analysis.get("candidates"),
            "invariance": inv}


if __name__ == "__main__":
    import glob
    names = sorted(os.path.basename(f)[:-5] for f in glob.glob(D + "/cases/*.json"))
    out = {}
    for n in names:
        try:
            out[n] = analyse_case(n)
            print("done", n, "maps", out[n]["invariance"]["n_maps"],
                  "distinct matrices", out[n]["invariance"]["n_distinct_doorway_matrices"], flush=True)
        except Exception as e:
            print("FAIL", n, repr(e)[:120], flush=True)
            out[n] = {"name": n, "error": repr(e)[:200]}
        json.dump(out, open(OUT + "configurational-invariance-summary.json", "w"), indent=1)
    print("ALL DONE", len(out))
