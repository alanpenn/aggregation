"""Stage C/D/E — solution graph, configurational comparison, diversity, diagrams.

Consumes the one-for-one (exhaustive) and two-for-two (bounded) results plus the
configurational comparison, builds the map-exchange graph, measures pairwise diversity,
and renders diagrams. Read-only over frozen data.
"""
import json
import statistics
from collections import defaultdict
from itertools import combinations

import networkx as nx
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection

from experiments.kilo.landscape_ctx import Context, SEL28, EXP


def load_maps():
    maps = {tuple(SEL28): {"removed": [], "added": [], "source": "base"}}
    p1 = EXP / "exchange-one-for-one.json"
    if p1.exists():
        for m in json.loads(p1.read_text())["distinct_feasible"]:
            maps.setdefault(tuple(m["ids"]), {"removed": m["removed"], "added": m["added"], "source": "1-for-1"})
    p2 = EXP / "exchange-two-for-two.json"
    if p2.exists():
        for m in json.loads(p2.read_text())["new_maps"]:
            maps.setdefault(tuple(m["ids"]), {"removed": m["removed"], "added": m["added"], "source": "2-for-2"})
    return maps


def main():
    ctx = Context()
    maps = load_maps()
    ids = list(maps)
    print("total distinct maps", len(ids))

    # solution graph: edge if same-cardinality exchange (symmetric difference of 2 = 1-for-1,
    # 4 = 2-for-2) between two discovered maps AND the exchange is one recorded as feasible.
    # Build edges from recorded exchanges (base-reachable) plus map-to-map differences.
    G = nx.Graph()
    for t in ids:
        G.add_node(t)
    # recorded exchanges connect base to produced maps
    base = tuple(SEL28)
    # 1-for-1 edges: base -> each 1-for-1 map (removed 1, added 1)
    p1 = EXP / "exchange-one-for-one.json"
    if p1.exists():
        for m in json.loads(p1.read_text())["distinct_feasible"]:
            G.add_edge(base, tuple(m["ids"]), kind="1-for-1", removed=sorted(m["removed"]), added=sorted(m["added"]))
    p2 = EXP / "exchange-two-for-two.json"
    if p2.exists():
        for m in json.loads(p2.read_text())["new_maps"]:
            t = tuple(m["ids"])
            # A 2-for-2 from the base: symmetric difference 4 from base; connect base->t.
            G.add_edge(base, t, kind="2-for-2", removed=sorted(m["removed"]), added=sorted(m["added"]))
    # also add map-to-map 1-for-1 edges among discovered maps (symmetric difference 2)
    nodes = list(G.nodes)
    for u, v in combinations(nodes, 2):
        if G.has_edge(u, v):
            continue
        if len(set(u) ^ set(v)) == 2:
            rem = sorted(set(u) - set(v)); add = sorted(set(v) - set(u))
            G.add_edge(u, v, kind="1-for-1", removed=rem, added=add)
    comps = list(nx.connected_components(G))
    degrees = dict(G.degree())
    graph_out = {
        "n_nodes": G.number_of_nodes(), "n_edges": G.number_of_edges(),
        "components": len(comps),
        "component_sizes": sorted((len(c) for c in comps), reverse=True),
        "max_degree": max(degrees.values()) if degrees else 0,
        "nodes": [{"ids": list(t), "degree": degrees[t], "source": maps[t]["source"]} for t in ids],
        "edges": [{"u": list(u), "v": list(v), **d} for u, v, d in G.edges(data=True)],
    }
    (EXP / "solution-graph.json").write_text(json.dumps(graph_out, indent=1))
    print("graph nodes", G.number_of_nodes(), "edges", G.number_of_edges(), "components", len(comps),
          "sizes", graph_out["component_sizes"][:10])

    # Stage D configurational comparison (reuse if present, else compute)
    cfgp = EXP / "configurational-comparison.json"
    if cfgp.exists():
        comp_rows = {tuple(r["ids"]): r for r in json.loads(cfgp.read_text())}
    else:
        comp_rows = {}
    # compute for any maps not yet in comparison
    missing = [t for t in ids if t not in comp_rows]
    for t in missing:
        M, st = ctx.door_depth(t)
        lm, g = ctx.line_metrics(t)
        gm = statistics.mean(v["mean_depth"] for v in lm.values())
        comp_rows[t] = {"ids": list(t), "is_base": tuple(SEL28) == t, "doorway_mean": st["mean"],
                        "doorway_median": st["median"], "doorway_max": st["max"],
                        "global_mean_depth": gm, "total_length": sum(float(ctx.pool[c].length) for c in t)}
    (EXP / "configurational-comparison.json").write_text(json.dumps(list(comp_rows.values()), indent=1))

    # Stage E diversity summary (base vs each), and global stats
    base_cfg = comp_rows[base]
    dv = []
    for t in ids:
        if t == base:
            continue
        shared = len(set(t) & set(base))
        dv.append({"ids": list(t), "shared_with_base": shared, "symdiff": len(set(t) ^ set(base)),
                   "doorway_mean_delta": comp_rows[t]["doorway_mean"] - base_cfg["doorway_mean"],
                   "global_md_delta": comp_rows[t]["global_mean_depth"] - base_cfg["global_mean_depth"],
                   "length_delta": comp_rows[t]["total_length"] - base_cfg["total_length"]})
    dm = [r["doorway_mean"] for r in comp_rows.values()]
    gm = [r["global_mean_depth"] for r in comp_rows.values()]
    L = [r["total_length"] for r in comp_rows.values()]
    diversity = {
        "n_maps": len(comp_rows),
        "doorway_mean_range": [min(dm), max(dm)], "doorway_mean_median": statistics.median(dm),
        "global_md_range": [min(gm), max(gm)],
        "length_range": [min(L), max(L)],
        "maps_better_both": sum(1 for t in ids if t != base and comp_rows[t]["doorway_mean"] < base_cfg["doorway_mean"]
                                and comp_rows[t]["total_length"] < base_cfg["total_length"]),
        "per_map": dv,
    }
    (EXP / "diversity-analysis.json").write_text(json.dumps(diversity, indent=1))
    print("diversity done; better-on-both", diversity["maps_better_both"])

    # ---- diagrams
    def seg(line):
        return [(float(line.start[0]), float(line.start[1])), (float(line.end[0]), float(line.end[1]))]

    def base_panel(ax):
        for poly in ctx.ck["opened"].values():
            x, y = poly.exterior.xy
            ax.fill(x, y, facecolor="white", edgecolor="#e8e8e8", linewidth=0.2, zorder=0)
        for poly in ctx.ck["occupied"].values():
            x, y = poly.exterior.xy
            ax.fill(x, y, facecolor="#9aa0a6", edgecolor="#5f6368", linewidth=0.3, zorder=1)
        ax.set_aspect("equal"); ax.axis("off")

    def save(fig, stem):
        for ext in ("svg", "png"):
            fig.savefig(EXP / f"{stem}.{ext}", dpi=200, bbox_inches="tight")
        print("wrote", stem)

    # 1. base map
    fig = Figure(figsize=(9, 9), layout="constrained"); FigureCanvasAgg(fig)
    ax = fig.subplots(); base_panel(ax)
    ax.add_collection(LineCollection([seg(ctx.pool[i]) for i in SEL28], colors="#e02020", linewidths=1.5, zorder=3))
    ax.autoscale_view(); ax.set_title("Certified 28-line map (base)")
    save(fig, "diagram-01-base-28")

    # 2. structurally different alternative: pick map with max symdiff from base (or best length)
    alt = max((t for t in ids if t != base), key=lambda t: (len(set(t) ^ set(base)),))
    fig = Figure(figsize=(9, 9), layout="constrained"); FigureCanvasAgg(fig)
    ax = fig.subplots(); base_panel(ax)
    ax.add_collection(LineCollection([seg(ctx.pool[i]) for i in alt], colors="#e02020", linewidths=1.5, zorder=3))
    ax.autoscale_view(); ax.set_title("Alternative feasible 28-line map")
    save(fig, "diagram-02-alternative-28")

    # 3. comparison highlighting exchanged lines (base vs a 1-for-1 alt)
    oneto = [t for t in ids if len(set(t) ^ set(base)) == 2]
    pick = oneto[0] if oneto else alt
    rem = sorted(set(base) - set(pick)); add = sorted(set(pick) - set(base))
    fig = Figure(figsize=(18, 9), layout="constrained"); FigureCanvasAgg(fig)
    ax1, ax2 = fig.subplots(1, 2)
    base_panel(ax1); base_panel(ax2)
    ax1.add_collection(LineCollection([seg(ctx.pool[i]) for i in base], colors="#cccccc", linewidths=1.0, zorder=2))
    ax1.add_collection(LineCollection([seg(ctx.pool[i]) for i in rem], colors="#0050ff", linewidths=3.0, zorder=3))
    ax2.add_collection(LineCollection([seg(ctx.pool[i]) for i in pick], colors="#cccccc", linewidths=1.0, zorder=2))
    ax2.add_collection(LineCollection([seg(ctx.pool[i]) for i in add], colors="#00a000", linewidths=3.0, zorder=3))
    ax1.autoscale_view(); ax2.autoscale_view()
    ax1.set_title("Removed (blue)"); ax2.set_title("Added (green)")
    save(fig, "diagram-03-exchange-highlight")

    # 4. scatter doorway mean vs length
    fig = Figure(figsize=(9, 7), layout="constrained"); FigureCanvasAgg(fig)
    ax = fig.subplots()
    xs = [comp_rows[t]["total_length"] for t in ids]
    ys = [comp_rows[t]["doorway_mean"] for t in ids]
    ax.scatter(xs, ys, s=12, c="#2659a0")
    ax.scatter([base_cfg["total_length"]], [base_cfg["doorway_mean"]], s=90, c="#e02020",
               marker="*", label="base 28", zorder=5)
    ax.set_xlabel("total axial length"); ax.set_ylabel("fixed-doorway mean depth")
    ax.set_title("28-line solution landscape"); ax.legend()
    save(fig, "diagram-04-depth-vs-length")

    # 5. solution graph (if informative)
    if G.number_of_nodes() > 10:
        fig = Figure(figsize=(11, 11), layout="constrained"); FigureCanvasAgg(fig)
        ax = fig.subplots()
        pos = nx.spring_layout(G, seed=40)
        nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.3, width=0.6)
        nx.draw_networkx_nodes(G, pos, ax=ax, node_size=[max(10, 20 * degrees[n]) for n in G.nodes],
                               node_color="#2659a0", alpha=0.8)
        nx.draw_networkx_nodes(G, pos, nodelist=[base], ax=ax, node_color="#e02020", node_size=120)
        ax.set_axis_off(); ax.set_title(f"Explored 28-line solution graph ({G.number_of_nodes()} maps)")
        save(fig, "diagram-05-solution-graph")
    print("diagrams done")


if __name__ == "__main__":
    main()
