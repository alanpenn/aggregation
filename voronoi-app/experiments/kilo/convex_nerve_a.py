"""Stage A — Nerve of the 596 maximal overlapping convex regions.

Read-only. Builds the exact nerve (all non-empty common intersections of the
closed stored convex polygons) to the 2-skeleton, distinguishes intersection
kinds, computes H0/H1/H2 and compares to the accessible-domain topology.

Stored closed convex polygons are convex (so intersection non-empty iff the
pair shares at least one point). We use exact predicates where feasible and
Shapely/GEOS for intersection dimension classification, recording the
dimension (2 = positive area, 1 = a segment, 0 = a point).
"""
import json
from collections import defaultdict, Counter
from fractions import Fraction
from itertools import combinations

import networkx as nx
from shapely.geometry import Polygon
from shapely.strtree import STRtree
from shapely.ops import unary_union

from experiments.kilo import _common as C


def load_regions():
    d = json.load(open(C.Path("research/flat40/maximal-regions.json")))
    keys = list(d["regions"])
    polys = []
    for k in keys:
        pts = [(float(Fraction(x)), float(Fraction(y))) for x, y in d["regions"][k]["vertices"]]
        polys.append(Polygon(pts))
    return keys, polys


def dim_of(geom, tol=1e-9):
    if geom.is_empty:
        return -1
    if isinstance(geom, Polygon):
        return 2 if geom.area > tol else 1
    # points / lines / collections
    gt = geom.geom_type
    if gt == "LineString":
        return 1 if geom.length > tol else 0
    if gt == "MultiLineString":
        return 1 if geom.length > tol else 0
    if gt == "Point":
        return 0
    if gt.startswith("Multi") or gt == "GeometryCollection":
        dims = [dim_of(g, tol) for g in geom.geoms]
        return max(dims) if dims else -1
    return 0


def homology(edges, triangles, n):
    """Z2-free integer homology ranks for a 2D complex with given 0/1 simplices.

    n = number of vertices (all isolated vertices counted as 0-simplices too).
    """
    # H0: components of the edge graph
    g = nx.Graph()
    g.add_nodes_from(range(n))
    g.add_edges_from(edges)
    b0 = nx.number_connected_components(g)
    # H1: E - V + C - rank(d2: C2->C1 on the component? use full)
    E = len(edges)
    V = n
    # rank of boundary map C2 -> C1 over Q (exact integer rank via fractions)
    tri = list(triangles)
    rank2 = boundary_rank2(tri, edges)
    b1 = E - V + b0 - rank2
    # H2 = C2 - rank2 (pure 2D complex, 3-skeleton empty) minus ... only if b2 = dim ker d2
    b2 = len(tri) - rank2
    return {"V": V, "E": E, "T": len(tri), "b0": b0, "b1": b1, "b2": b2, "rank_d2": rank2}


def boundary_rank2(triangles, edges):
    if not triangles:
        return 0
    edge_index = {frozenset(e): i for i, e in enumerate(edges)}
    rows = len(edges)
    cols = len(triangles)
    # matrix M (rows=edges, cols=tris), M[e,t] = incidence(+/-1)
    M = [[0] * cols for _ in range(rows)]
    for j, (a, b, c) in enumerate(triangles):
        for x, y in ((a, b), (b, c), (a, c)):
            i = edge_index[frozenset((x, y))]
            M[i][j] = 1
    # rank over Q via integer fraction Gaussian elimination
    import fractions
    M = [[fractions.Fraction(v) for v in row] for row in M]
    rank = 0
    col = 0
    r = 0
    for c in range(cols):
        piv = None
        for i in range(r, rows):
            if M[i][c] != 0:
                piv = i
                break
        if piv is None:
            continue
        M[r], M[piv] = M[piv], M[r]
        pv = M[r][c]
        M[r] = [v / pv for v in M[r]]
        for i in range(rows):
            if i != r and M[i][c] != 0:
                f = M[i][c]
                M[i] = [a - f * b for a, b in zip(M[i], M[r])]
        r += 1
        rank += 1
        if r == rows:
            break
    return rank


def main():
    keys, polys = load_regions()
    n = len(polys)
    tree = STRtree(polys)
    # pairwise intersections
    pairs = []
    dim_pairs = Counter()
    for i, p in enumerate(polys):
        for j in tree.query(p):
            j = int(j)
            if j <= i:
                continue
            inter = p.intersection(polys[j])
            d = dim_of(inter)
            if d >= 0:
                pairs.append((i, j))
                dim_pairs[d] += 1
    print("pairwise intersections:", len(pairs), "by dim", dict(dim_pairs))
    # 1-skeleton
    edges = pairs
    # triangles (2-simplices): triple common intersection must be non-empty
    adj = defaultdict(set)
    for i, j in pairs:
        adj[i].add(j)
        adj[j].add(i)
    triangles = []
    tri_dim = Counter()
    for i, j in pairs:
        common = adj[i] & adj[j]
        for k in common:
            if k <= j:
                continue
            inter = polys[i].intersection(polys[j]).intersection(polys[k])
            d = dim_of(inter)
            if d >= 0:
                triangles.append((i, j, k))
                tri_dim[d] += 1
    print("triangles (non-empty triple):", len(triangles), "by dim", dict(tri_dim))

    # homology from 2-skeleton
    h = homology(edges, triangles, n)
    print("Nerve (2-skeleton) topology:", h)

    # one-skeleton-only (clique graph) for contrast
    h1_skel = h["E"] - h["V"] + h["b0"]
    print("1-skeleton only: b1 =", h1_skel)

    # accessible domain topology
    d = json.load(open(C.Path("research/flat40/maximal-regions.json")))
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    import shapely
    from shapely.ops import unary_union as uu
    cover = uu(polys)
    print("accessible components:", len(getattr(accessible, "geoms", [accessible])))
    holes = 0
    for part in getattr(accessible, "geoms", [accessible]):
        holes += len(part.interiors)
    print("accessible total interior rings:", holes)
    print("cover holes:", len(cover.interiors))

    result = {
        "regions": n,
        "pair_intersections": len(pairs),
        "pair_dim": dict(dim_pairs),
        "triangles": len(triangles),
        "tri_dim": dict(tri_dim),
        "nerve_2skel": h,
        "nerve_1skel_b1": h1_skel,
        "accessible_holes": holes,
        "cover_holes": len(cover.interiors),
    }
    out = C.Path("diagnostics/strict-generalisation/convex-nerve-1")
    out.mkdir(parents=True, exist_ok=True)
    (out / "stageA-nerve.json").write_text(json.dumps(result, indent=1))
    print("written", out / "stageA-nerve.json")


if __name__ == "__main__":
    main()
