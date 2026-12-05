"""Shared helpers for the axial configurational-invariance experiment.

Reuses the cached landscape context (candidate pool, cand->regions, cand->doors, exact
fast rank, intersection graph). Adds conventional axial-graph measures with explicit
conventions:
  * mean depth: MD_i = sum_j d(i,j)/(n-1), unweighted axial steps
  * inverse mean depth integration: 1/(MD_i+1)
  * conventional space syntax integration: RA = 2(MD-1)/(n-2); RRA = RA/D_n with
    D_n = 2{n(log2((n+2)/3)-1)+1}/((n-1)(n-2)); integration = 1/RRA.
  * choice: unweighted shortest-path betweenness, normalized (networkx convention:
    normalized=True; endpoints excluded; scores divided by 2/((n-1)(n-2)) for undirected).
Fixed-location incidence:
  * doorway -> visible selected lines (authoritative 596 positive-interior predicate)
  * convex region -> positively traversing selected lines
"""
import json
from math import log2

import networkx as nx

from experiments.kilo.landscape_ctx import Context, SEL28, EXP


def mean_depths(g):
    n = g.number_of_nodes()
    md = {}
    for node in g.nodes:
        lengths = nx.single_source_shortest_path_length(g, node)
        md[node] = sum(lengths.values()) / (n - 1) if n > 1 else 0.0
    return md


def inverse_md(md):
    return {k: 1.0 / (v + 1.0) for k, v in md.items()}


def conventional_integration(md):
    """Space-syntax RA/RRA integration from mean depth. Returns (RA, RRA, integration)."""
    n = len(md)
    dn = (2.0 * (n * (log2((n + 2) / 3.0) - 1.0) + 1.0)) / ((n - 1) * (n - 2))
    ra, rra, integ = {}, {}, {}
    for k, m in md.items():
        r = 2.0 * (m - 1.0) / (n - 2)
        rr = r / dn
        ra[k] = r
        rra[k] = rr
        integ[k] = 1.0 / rr if rr != 0 else 0.0
    return ra, rra, integ


def choice(g):
    """Unweighted shortest-path betweenness, normalized. networkx: normalized=True,
    endpoints excluded, rescaled by 2/((n-1)(n-2)). We also return raw (unnormalized)."""
    norm = nx.betweenness_centrality(g, normalized=True)
    raw = nx.betweenness_centrality(g, normalized=False)
    return norm, raw


def visible(cands_rows):
    return cands_rows


def doorway_visibility(ctx, lines):
    from experiments.kilo.axial_depth_experiment import visible_lines
    return [visible_lines(ctx.ck, d, lines) for d in ctx.ck["doors"]]


def region_visibility(ctx, lines):
    from voronoi_app.region_incidence_angular import exact_region_lines
    from voronoi_app.exact_axial import _segment_graph
    # exact_region_lines expects rings dict; returns region_key -> set(local line indices)
    return exact_region_lines(lines, ctx.ck["rings"])


def depth_matrix_from_sets(g, sets, m):
    """m x m min axial-graph-step matrix between any line in sets[i] and sets[j].
    Returns list-of-lists of ints or None; None diagonal =0."""
    node_dist = {s: nx.single_source_shortest_path_length(g, s) for s in g.nodes}
    M = [[None] * m for _ in range(m)]
    for i in range(m):
        for j in range(m):
            if i == j:
                M[i][j] = 0
                continue
            best = None
            for a in sets[i]:
                da = node_dist.get(a, {})
                for b in sets[j]:
                    dd = da.get(b)
                    if dd is not None and (best is None or dd < best):
                        best = dd
            M[i][j] = best
    return M
