"""Axial mean depth and the configurational consequences of line removal.

Read-only experiment. Builds the conventional axial graph (one node per complete
selected axial line; an edge for every genuine exact physical intersection), computes
space-syntax measures using the project conventions, computes fixed-doorway axial depth
with the authoritative 596-region physical line-of-sight door predicate, compares
29-H vs the certified 28-line map, tests every single-line deletion of the 28-map, and
records rankings and interpretation.

Conventions (from src/voronoi_app/analysis.py):
  mean_depth(node) = sum_{v in V} dist(node, v) / (|V| - 1)
  integration(node) = 1 / (mean_depth(node) + 1)
Distances are unweighted topological (number of axial-graph steps) on the line graph,
NOT the embedded axial segment graph used for circulation.
"""
import json
from collections import defaultdict, Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations

import networkx as nx
import numpy as np
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.region_incidence_angular import halfplanes, positive_interior, exact_region_lines
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.exact_axial import candidate_graph, _segment_graph, _intersections
from experiments.kilo import _common as C

OUT = C.BASE / "axial-depth-reduction-1"
SEL28 = json.loads((C.BASE / "convex-nerve-1" / "stageC" / "certificate-28.json").read_text())["selection"]


def line_graph(lines):
    g = candidate_graph(lines)
    return g


def measures(g):
    n = g.number_of_nodes()
    md = {}
    for node in g.nodes:
        lengths = nx.single_source_shortest_path_length(g, node)
        # if disconnected, depths are infinite; report per reachable component size
        reach = len(lengths)
        if n > 1:
            md[node] = sum(lengths.values()) / (n - 1) if reach == n else float("inf")
    return md


def integration_from_md(md):
    return {k: (1.0 / (v + 1.0) if np.isfinite(v) else 0.0) for k, v in md.items()}


def betweenness(g):
    return nx.betweenness_centrality(g, normalized=True)


def door_points(inputs, idx, opened, polygons):
    doors, _ = extract_doors(inputs, idx, set(opened), polygons)
    return doors


def incident_regions(ck, door):
    p = _exact_point((Fraction(door["point"][0]), Fraction(door["point"][1])))
    cand = [int(j) for j in ck["tree"].query(_outward_bounds(p, p))]
    return [ck["keys"][j] for j in cand
            if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in ck["planes"][ck["keys"][j]])]


def visible_lines(ck, door, sel_local_lines):
    """A selected line (local index) is visible from the door iff it positively traverses
    an incident 596 region of the door."""
    inc = incident_regions(ck, door)
    vis = []
    for li, line in enumerate(sel_local_lines):
        for k in inc:
            if positive_interior(line.start, line.end, ck["planes"][k]):
                vis.append(li)
                break
    return vis


def door_depth_matrix(g, door_vis, n_doors):
    """Ordered doorway-pair minimum axial-graph steps via multi-source BFS.

    depth[o][d] = min over o-line, d-line of graph distance. None if disconnected.
    """
    dist = {}
    # all-pairs BFS from every node once
    from collections import deque
    node_dist = {}
    for src in g.nodes:
        d = nx.single_source_shortest_path_length(g, src)
        node_dist[src] = d
    M = [[None] * n_doors for _ in range(n_doors)]
    for o in range(n_doors):
        for d in range(n_doors):
            best = None
            for lo in door_vis[o]:
                for ld in door_vis[d]:
                    dd = node_dist[lo].get(ld)
                    if dd is not None and (best is None or dd < best):
                        best = dd
            M[o][d] = best
    return M


def matrix_stats(M, n_doors):
    vals, disconnected = [], 0
    for o in range(n_doors):
        for d in range(n_doors):
            if o == d:
                continue
            v = M[o][d]
            if v is None:
                disconnected += 1
            else:
                vals.append(v)
    arr = np.array(vals, dtype=float)
    return {"pairs": len(vals) + disconnected, "disconnected_pairs": disconnected,
            "mean": float(arr.mean()) if len(arr) else None,
            "median": float(np.median(arr)) if len(arr) else None,
            "max": float(arr.max()) if len(arr) else None,
            "min": float(arr.min()) if len(arr) else None,
            "distribution": dict(Counter(int(x) for x in arr))}


def build_checker():
    inputs = C.load_inputs()
    opened, occupied, accessible, B = _domain(inputs)
    polygons, _, _ = _settlement(inputs)
    clear = LineClearance(accessible, B, original_obstacles=occupied.values())
    idx = IndexedClearance(clear)
    reg = json.load(open(C.Path("research/flat40/maximal-regions.json")))["regions"]
    keys = list(reg)
    rings = {}
    polys = []
    for k in keys:
        pts = [tuple(Fraction(t) for t in v) for v in reg[k]["vertices"]]
        if pts[0] != pts[-1]:
            pts = pts + [pts[0]]
        rings[k] = pts
        polys.append(Polygon([(float(p[0]), float(p[1])) for p in pts]))
    ck = {"inputs": inputs, "opened": opened, "occupied": occupied, "accessible": accessible,
          "B": B, "polygons": polygons, "clear": clear, "keys": keys, "rings": rings,
          "planes": {k: halfplanes(rings[k]) for k in keys},
          "tree": STRtree(polys), "pool": C.load_lines().candidates}
    ck["doors"] = door_points(inputs, idx, opened, polygons)
    ck["blocks"] = inputs["topology"]["topology"]["occupied_blocks"]
    return ck


def hard_constraints(ck, sel):
    """Return failing hard constraints for selecting `sel` (global pool indices)."""
    pool = ck["pool"]
    lines = [pool[i] for i in sorted(sel)]
    # clearance
    fails = []
    if not all(ck["clear"].permits_exact(l.start, l.end) for l in lines):
        fails.append("clearance")
    if len(sel) < 2:
        return ["too-few"], {}
    g = line_graph(lines)
    # convex coverage (596)
    rc = exact_region_lines(lines, ck["rings"])
    if any(not rc.get(k) for k in ck["keys"]):
        fails.append("convex")
    # doorway visibility (596 physical)
    vis = [visible_lines(ck, d, lines) for d in ck["doors"]]
    if any(not v for v in vis):
        fails.append("doorway")
    # connectivity (line graph)
    if nx.number_connected_components(g) != 1:
        fails.append("connectivity")
    # winding (exact production validator)
    w = evaluate_circulation_lines(ck["polygons"], lines, ck["blocks"], ck["clear"])
    if w["independent_circulation_rank"] != 24:
        fails.append("winding")
    info = {"rank": w["independent_circulation_rank"],
            "nodes": g.number_of_nodes(), "edges": g.number_of_edges(),
            "door_vis_sizes": [len(v) for v in vis]}
    return fails, info


def selected(label):
    ids, _ = C.selected(label)
    return sorted(set(ids))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ck = build_checker()
    pool = ck["pool"]
    n_doors = len(ck["doors"])
    maps = {"29-H": selected("29-H"), "29-S": selected("29-S"),
            "31-H": selected("31-H"), "28": sorted(SEL28)}

    per_map = {}
    for name, sel in maps.items():
        lines = [pool[i] for i in sel]
        g = line_graph(lines)
        md = measures(g)
        integ = integration_from_md(md)
        bt = betweenness(g)
        vis = [visible_lines(ck, d, lines) for d in ck["doors"]]
        M = door_depth_matrix(g, vis, n_doors)
        stats = matrix_stats(M, n_doors)
        unseen = [i for i, v in enumerate(vis) if not v]
        per_map[name] = {
            "ids": sel, "nodes": g.number_of_nodes(), "edges": g.number_of_edges(),
            "connected": nx.number_connected_components(g) == 1,
            "components": nx.number_connected_components(g),
            "global_mean_depth": float(np.mean([v for v in md.values() if np.isfinite(v)])),
            "mean_depth_by_line": {i: (None if not np.isfinite(md[k]) else round(md[k], 6))
                                   for k, i in zip(g.nodes, sel)},
            "integration_by_line": {i: round(integ[k], 6) for k, i in zip(g.nodes, sel)},
            "betweenness_by_line": {i: round(bt[k], 6) for k, i in zip(g.nodes, sel)},
            "mean_depth_min": float(np.min([v for v in md.values() if np.isfinite(v)])),
            "mean_depth_max": float(np.max([v for v in md.values() if np.isfinite(v)])),
            "doorway_depth": stats,
            "doors_without_visibility": unseen,
        }
        print(name, "nodes", g.number_of_nodes(), "edges", g.number_of_edges(),
              "gMD %.4f" % per_map[name]["global_mean_depth"],
              "doorMean", stats["mean"], "disc", stats["disconnected_pairs"], flush=True)

    # ---- Section 4: 29-H vs 28 change
    gH = line_graph([pool[i] for i in maps["29-H"]])
    g28 = line_graph([pool[i] for i in maps["28"]])
    visH = [visible_lines(ck, d, [pool[i] for i in maps["29-H"]]) for d in ck["doors"]]
    vis28 = [visible_lines(ck, d, [pool[i] for i in maps["28"]]) for d in ck["doors"]]
    # align: door visibility returns local indices into each map's line list; convert to global line ids
    Hids = maps["29-H"]; ids28 = maps["28"]
    visH_g = [sorted({Hids[l] for l in v}) for v in visH]
    vis28_g = [sorted({ids28[l] for l in v}) for v in vis28]
    MH = door_depth_matrix(gH, visH, n_doors)
    M28 = door_depth_matrix(g28, vis28, n_doors)
    calt_29_global = [i for i in Hids if i not in ids28]
    change = {"global_mean_depth_delta": per_map["28"]["global_mean_depth"] - per_map["29-H"]["global_mean_depth"],
              "doorway_mean_delta": per_map["28"]["doorway_depth"]["mean"] - per_map["29-H"]["doorway_depth"]["mean"]}
    increased = equal = decreased = disc_added = 0
    max_inc = 0
    inc_pairs = []
    for o in range(n_doors):
        for d in range(n_doors):
            if o == d:
                continue
            a, b = MH[o][d], M28[o][d]
            if a is None and b is None: continue
            if b is None and a is not None:
                disc_added += 1; continue
            if a is None: continue
            if b > a:
                increased += 1; max_inc = max(max_inc, b - a); inc_pairs.append((o, d, a, b))
            elif b == a: equal += 1
            else: decreased += 1
    total_pairs = increased + equal + decreased + disc_added
    # lost edges of 29-H
    HE = {tuple(sorted(e)) for e in gH.edges}
    E28 = {tuple(sorted(e)) for e in g28.edges}
    # map local->global
    HEg = {tuple(sorted((Hids[i], Hids[j]))) for i, j in HE}
    E28g = {tuple(sorted((ids28[i], ids28[j]))) for i, j in E28}
    lost_edges = sorted(HEg - E28g)
    section4 = {
        "removed_line": 1054,
        "global_mean_depth_change": change["global_mean_depth_delta"],
        "doorway_mean_depth_change": change["doorway_mean_delta"],
        "max_doorway_pair_increase": max_inc,
        "pairs_increased": increased, "pairs_equal": equal, "pairs_decreased": decreased,
        "pairs_newly_disconnected": disc_added, "total_pairs": total_pairs,
        "proportion_increased": increased / total_pairs if total_pairs else None,
        "lost_axial_connections_global_ids": [list(e) for e in lost_edges],
        "example_increased_pairs": inc_pairs[:30],
    }
    (OUT / "comparison-29H-vs-28.json").write_text(json.dumps({**per_map["29-H"], "vs_28": section4}, indent=1))

    # ---- Section 5: every single-line deletion of the 28-map
    base_M = M28
    base_mean = per_map["28"]["doorway_depth"]["mean"]
    deletions = []
    for l in ids28:
        sel = [i for i in ids28 if i != l]
        fails, info = hard_constraints(ck, set(sel))
        rec = {"removed": l, "hard_failures": fails, "admissible": not fails}
        if not fails:
            lines = [pool[i] for i in sel]
            g = line_graph(lines)
            vis = [visible_lines(ck, d, lines) for d in ck["doors"]]
            M = door_depth_matrix(g, vis, n_doors)
            st = matrix_stats(M, n_doors)
            rec.update({"doorway_mean": st["mean"], "doorway_mean_delta": st["mean"] - base_mean,
                        "global_mean_depth": float(np.mean(list(measures(g).values()))),
                        "nodes": g.number_of_nodes(), "edges": g.number_of_edges()})
        deletions.append(rec)
    admissible = [r for r in deletions if r["admissible"]]
    admissible.sort(key=lambda r: r["doorway_mean_delta"])
    (OUT / "deletion-impacts.json").write_text(json.dumps({
        "base_28_doorway_mean": base_mean,
        "n_admissible": len(admissible),
        "n_inadmissible": sum(1 for r in deletions if not r["admissible"]),
        "ranked_admissible": admissible,
        "all": deletions,
    }, indent=1))
    print("admissible single deletions of 28:", [r["removed"] for r in admissible])

    # ---- summary
    summary = {
        "conventions": {
            "mean_depth": "sum topological distances / (n-1) on conventional axial line graph",
            "integration": "1/(mean_depth+1)",
            "distance": "unweighted number of axial-graph steps (line graph), not segment graph",
            "doorway_visibility": "authoritative 596-region positive-interior physical line-of-sight",
            "doorway_depth": "min axial-graph steps between any visible line at origin and any at destination",
        },
        "maps": {k: {kk: per_map[k][kk] for kk in ("nodes", "edges", "components", "global_mean_depth",
                 "mean_depth_min", "mean_depth_max")} for k in per_map},
        "doorway_stats": {k: per_map[k]["doorway_depth"] for k in per_map},
        "section4_29H_vs_28": section4,
        "admissible_deletions": [r["removed"] for r in admissible],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print("written", OUT)


if __name__ == "__main__":
    main()
