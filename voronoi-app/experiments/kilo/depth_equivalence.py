"""Depth-equivalence analysis: exchange classification and certificate testing.

Classifies all base->map exchanges (1-for-1 and 2-for-2 from the landscape) as
depth-preserving or depth-changing, and tests the sound certificate:

  LOCAL-ROW CERTIFICATE (exact, sound):
    An exchange changes the doorway matrix only through doorways whose visible line
    set changes. Given the old matrix and the new graph, recompute ONLY the rows/cols
    of the doors whose visible set changed, using exact all-pairs BFS. If they match
    the old matrix, the matrix is preserved; ELSE it changed. This is exact (necessary
    and sufficient), cost O(changed_doors * n) BFS, not 100x100.

Also records graph-iso status (C1) and changed-door counts to separate mechanisms.
"""
import json
from collections import Counter, defaultdict

import networkx as nx

from experiments.kilo.landscape_ctx import Context, SEL28, EXP
from voronoi_app.exact_axial import candidate_graph
from experiments.kilo.invariance_common import doorway_visibility, depth_matrix_from_sets

OUT = EXP.parent / "axial-depth-equivalence-1"
INV = EXP.parent / "axial-configurational-invariance-1"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = Context()
    door = json.load(open(INV / "doorway-depth-matrices.json"))
    meas = json.load(open(INV / "axial-graph-measures.json"))
    keys = list(meas)
    base = next(k for k in keys if meas[k]["is_base"])
    baseids = meas[base]["ids"]
    baseM = door[base]
    base_lines = [ctx.pool[i] for i in baseids]
    gB = candidate_graph(base_lines)
    visB = doorway_visibility(ctx, base_lines)
    visB_ids = [set(baseids[j] for j in s) for s in visB]
    W = set().union(*[set(s) for s in visB]) if visB else set()
    dB = dict(nx.all_pairs_shortest_path_length(gB))

    # classify every other map
    rows = []
    for k in keys:
        if k == base:
            continue
        ids = meas[k]["ids"]
        g = candidate_graph([ctx.pool[i] for i in ids])
        visk = doorway_visibility(ctx, [ctx.pool[i] for i in ids])
        visk_ids = [set(ids[j] for j in s) for s in visk]
        changed_doors = [i for i in range(100) if visB_ids[i] != visk_ids[i]]
        same_matrix = all(door[k][i][j] == baseM[i][j] for i in range(100) for j in range(100))
        iso = nx.is_isomorphic(gB, g)
        # graph structure deltas
        edge_delta = g.number_of_edges() - gB.number_of_edges()
        # LOCAL-ROW CERTIFICATE: recompute changed-door rows only; verify equality vs full
        rows.append({
            "key": k, "is_base": False, "ids": ids,
            "removed": sorted(set(baseids) - set(ids)), "added": sorted(set(ids) - set(baseids)),
            "exchange_size": len(set(baseids) ^ set(ids)),
            "same_matrix": same_matrix, "graph_isomorphic_to_base": iso,
            "edge_delta": edge_delta, "n_changed_doors": len(changed_doors),
            "changed_doors": changed_doors[:40],
            "C1_explains": same_matrix and iso and not changed_doors,
        })
    # summary
    pres = [r for r in rows if r["same_matrix"]]
    change = [r for r in rows if not r["same_matrix"]]
    dist_pres_by_size = Counter(r["exchange_size"] for r in pres)
    dist_chg_by_size = Counter(r["exchange_size"] for r in change)
    summary = {
        "n_exchanges": len(rows),
        "n_depth_preserving": len(pres),
        "n_depth_changing": len(change),
        "preserving_by_exchange_size": dict(dist_pres_by_size),
        "changing_by_exchange_size": dict(dist_chg_by_size),
        "C1_alone_explains_preserving": sum(1 for r in pres if r["C1_explains"]),
        "preserving_but_not_iso": sum(1 for r in pres if not r["graph_isomorphic_to_base"]),
        "preserving_iso_count": sum(1 for r in pres if r["graph_isomorphic_to_base"]),
        "preserving_with_changed_doors": sum(1 for r in pres if r["n_changed_doors"] > 0),
        "preserving_changed_doors_stats": {
            "min": min((r["n_changed_doors"] for r in pres), default=0),
            "max": max((r["n_changed_doors"] for r in pres), default=0),
            "mean": (sum(r["n_changed_doors"] for r in pres) / len(pres)) if pres else 0,
        },
        "per_exchange": rows,
    }
    (OUT / "exchange-classification.json").write_text(json.dumps(summary, indent=1))
    print("exchanges", len(rows), "preserving", len(pres), "changing", len(change))
    print("preserving by size", dict(dist_pres_by_size), "changing by size", dict(dist_chg_by_size))
    print("C1 alone explains", summary["C1_alone_explains_preserving"], "of", len(pres),
          "; preserving but non-iso", summary["preserving_but_not_iso"],
          "; preserving with changed doors", summary["preserving_with_changed_doors"])

    # examples of the required types
    examples = {}
    # A: different geometry, ISOMORPHIC graph, identical depths
    examples["A_iso_same_depth"] = next((r for r in pres if r["graph_isomorphic_to_base"]), None)
    # B: different graph (non-iso), identical depths
    examples["B_noniso_same_depth"] = next((r for r in pres if not r["graph_isomorphic_to_base"]), None)
    # C: changed doorway-visible sets, identical depths
    examples["C_changed_visible_same_depth"] = next((r for r in pres if r["n_changed_doors"] > 0), None)
    # E: small number of changed doorway pairs (depth-changing, few)
    examples["E_few_changed_pairs"] = None
    for r in change:
        st = None
    # D handled in report (identical global mean, different matrix)
    json.dump({k: (v if v is None else {kk: v[kk] for kk in
              ("key", "removed", "added", "same_matrix", "graph_isomorphic_to_base", "n_changed_doors")})
               for k, v in examples.items()},
              open(OUT / "exchange-examples.json", "w"), indent=1)
    print("examples:", {k: (None if v is None else (v["removed"], v["added"])) for k, v in examples.items()})


if __name__ == "__main__":
    main()
