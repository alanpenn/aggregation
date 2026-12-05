"""Main measures pass: conventional axial measures + fixed-doorway depth for all maps.

Writes axial-graph-measures.json and doorway-depth-matrices.json incrementally.
"""
import json
from statistics import mean, pstdev

import numpy as np
import networkx as nx

from experiments.kilo.landscape_ctx import Context, SEL28, EXP
from experiments.kilo.invariance_common import (
    mean_depths, inverse_md, conventional_integration, choice,
    doorway_visibility, depth_matrix_from_sets,
)
from voronoi_app.exact_axial import candidate_graph

OUT = Context  # placeholder
D = None


def run(out_dir):
    ctx = Context()
    d = json.load(open(EXP / "feasible-28-maps.json"))
    maps = [(tuple(m["ids"]), sorted(m["ids"])) for m in d["maps"]]
    measures = {}
    doorway = {}
    ckpt = out_dir / "measures-checkpoint.json"
    for idx, (tkey, sel) in enumerate(maps):
        lines = [ctx.pool[i] for i in sel]
        g = candidate_graph(lines)
        md = mean_depths(g)
        imd = inverse_md(md)
        ra, rra, integ = conventional_integration(md)
        btw_n, btw_raw = choice(g)
        # fixed-doorway depth
        vis = doorway_visibility(ctx, lines)
        M = depth_matrix_from_sets(g, vis, len(vis))
        measures[",".join(map(str, sel))] = {
            "ids": sel, "is_base": sel == sorted(SEL28),
            "n": g.number_of_nodes(), "edges": g.number_of_edges(),
            "connected": nx.number_connected_components(g) == 1,
            "md": {sel[k]: md[k] for k in g.nodes},
            "imd": {sel[k]: imd[k] for k in g.nodes},
            "integration_RRA": {sel[k]: integ[k] for k in g.nodes},
            "choice_norm": {sel[k]: btw_n[k] for k in g.nodes},
            "choice_raw": {sel[k]: btw_raw[k] for k in g.nodes},
            "degree": {sel[k]: g.degree(k) for k in g.nodes},
            "global_md": float(np.mean([md[k] for k in g.nodes])),
            "mean_integration_RRA": float(np.mean([integ[k] for k in g.nodes])),
            "mean_choice_norm": float(np.mean([btw_n[k] for k in g.nodes])),
            "max_choice_norm": float(np.max([btw_n[k] for k in g.nodes])) if len(g) else 0.0,
            "total_length": float(sum(float(ctx.pool[i].length) for i in sel)),
        }
        doorway[",".join(map(str, sel))] = M
        if idx % 40 == 0:
            json.dump({"n_done": idx}, open(ckpt, "w"))
            print("done", idx, flush=True)
    (out_dir / "axial-graph-measures.json").write_text(json.dumps(measures))
    (out_dir / "doorway-depth-matrices.json").write_text(json.dumps(doorway))
    print("written measures for", len(measures), "maps", flush=True)


if __name__ == "__main__":
    import sys
    out = EXP.parent / "axial-configurational-invariance-1"
    out.mkdir(parents=True, exist_ok=True)
    run(out)
