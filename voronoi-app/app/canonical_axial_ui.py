"""Streamlit controls for the frozen canonical axial-map optimiser v1.0.0.

This module is the UI layer. It does not contain any optimisation logic: it calls the shared
adapter ``voronoi_app.canonical_axial`` (which imports the frozen research optimiser,
certifier and topological evaluator) and renders the result with the established inspection
conventions (white background, numbered building footprints, prominent red selected lines,
faint blue exact maximal-convex regions, equal aspect, complete plotting extent).
"""
from hashlib import sha256

import matplotlib
matplotlib.use("Agg")
import streamlit as st
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure

import voronoi_app.canonical_axial as CA

METHOD = "Canonical axial map – Lexicographic optimiser v1.0.0"
TERRAIN_LABEL = {
    "flat": "Flat", "hill": "Hill", "ridge": "Ridge", "shoulder": "Shoulder",
    "converging_valleys": "Converging Valleys", "twin_peaks": "Twin Peaks",
}
_STATE = "canonical_axial_state"


def _extent(buildings_polys, segment_endpoints, margin_frac=0.05):
    xs = []; ys = []
    for p in buildings_polys:
        b = p.bounds
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
    for (x0, y0), (x1, y1) in segment_endpoints:
        xs += [x0, x1]; ys += [y0, y1]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    m = margin_frac * max(x1 - x0, y1 - y0)
    return (x0 - m, y0 - m, x1 + m, y1 + m)


def _segments(case, selection):
    return [((float(case.problem.lines[i].start[0]), float(case.problem.lines[i].start[1])),
             (float(case.problem.lines[i].end[0]), float(case.problem.lines[i].end[1])))
            for i in selection]


def render_map(case, selection, *, selected_color="#b3201e", show_numbers=True,
               show_regions=True, show_doors=False, show_intersections=True,
               title=True, extent=None, highlight_segments=(), highlight_color="#2ca02c",
               line_width=1.6):
    """Build a Matplotlib Figure for a canonical case selection (no candidate IDs labelled)."""
    from voronoi_app.angular import _intersections
    from fractions import Fraction
    P = case.problem
    polys = [p for p in P.polygons.values() if p.geom_type == "Polygon"]
    segs = _segments(case, selection)
    ext = extent if extent is not None else _extent(polys, segs)

    fig = Figure(figsize=(8.2, 8.5))
    ax = fig.add_subplot(111)
    ax.set_xlim(ext[0], ext[2]); ax.set_ylim(ext[1], ext[3])
    ax.set_aspect("equal"); ax.set_axis_off(); ax.set_facecolor("white")

    if show_regions:
        regs = [[(float(x), float(y)) for x, y in poly.exterior.coords]
                for poly in P.regions.values() if poly.geom_type == "Polygon"]
        ax.add_collection(PolyCollection(regs, facecolors="none", edgecolors="#9fc4dd",
                                         linewidths=0.25, alpha=0.55, zorder=1))
    # building footprints (occupying cells) shaded, others very light
    bld_keys = set(case.problem.occupied) if hasattr(case.problem, "occupied") else set()
    face = ["#d9d4cc" if k in bld_keys else "#f4f2ee" for k in P.polygons]
    ax.add_collection(PolyCollection([list(p.exterior.coords) for p in P.polygons.values()],
                                     facecolors=face, edgecolors="#c2b8a8",
                                     linewidths=0.3, zorder=2))
    ax.add_collection(LineCollection(segs, colors=selected_color, linewidths=line_width,
                                     zorder=4, capstyle="round"))
    if highlight_segments:
        ax.add_collection(LineCollection(highlight_segments, colors=highlight_color,
                                         linewidths=line_width + 0.6, zorder=5))
    if show_intersections:
        pts = set()
        lines = [P.lines[i] for i in selection]
        for i in range(len(lines)):
            for j in range(i + 1, len(lines)):
                for p in _intersections(
                        (Fraction(lines[i].start[0]), Fraction(lines[i].start[1])),
                        (Fraction(lines[i].end[0]), Fraction(lines[i].end[1])),
                        (Fraction(lines[j].start[0]), Fraction(lines[j].start[1])),
                        (Fraction(lines[j].end[0]), Fraction(lines[j].end[1]))):
                    pts.add((float(p[0]), float(p[1])))
        if pts:
            xs, ys = zip(*pts)
            ax.plot(xs, ys, linestyle="none", marker="o", markersize=1.1,
                    markerfacecolor="#000000", markeredgecolor="none", alpha=0.85, zorder=5)
    if show_doors:
        for d in P.doors:
            ax.plot(float(Fraction(d["point"][0])), float(Fraction(d["point"][1])),
                    marker="s", markersize=2.4, color="#027f83", zorder=6)
    if show_numbers:
        for k, label in _building_labels(case).items():
            pt = P.polygons[k].representative_point()
            ax.text(pt.x, pt.y, str(label), fontsize=4.4, ha="center", va="center",
                    color="#1a1a1a", zorder=7)
    if title:
        ax.set_title(f"Canonical axial map {case.key} · {len(selection)} lines", loc="left",
                     fontsize=10)
    fig.tight_layout()
    return fig


def _building_labels(case):
    """Original building number per polygon cell (from the settlement building_labels)."""
    import json
    from voronoi_app.batch_methods import _settlement
    settlement = case.problem.inputs.get("settlement", {})
    labels = settlement.get("building_labels", {})
    out = {}
    for k, num in labels.items():
        try:
            out[int(k)] = int(num)
        except (TypeError, ValueError):
            continue
    return out


def _session():
    return st.session_state.setdefault(_STATE, {"results": {}, "errors": {}})


def show_canonical_controls():
    """Render the canonical mode controls; return (terrain, seed, config, number_selected)."""
    available = [(t, s) for t in CA.TERRAINS for s in CA.SEEDS if CA.case_available(t, s)]
    labels = [f"{TERRAIN_LABEL.get(t, t).title()} — seed {s}" for t, s in available]
    if not available:
        st.error("No saved exact canonical geometry is available for any configuration.")
        return None
    idx = st.selectbox("Canonical configuration (saved exact geometry)", range(len(labels)),
                       format_func=labels.__getitem__, key="canonical_case_select")
    terrain, seed = available[idx]
    terrain = terrain
    with st.expander("Optimisation configuration (visible in metadata)", expanded=False):
        c1, c2 = st.columns(2)
        b2 = c1.number_input("Cardinality search budget (two-for-one)",
                             min_value=1, value=CA.DEFAULT_CONFIG["budget_two_for_one"],
                             step=1000, key="canonical_budget_two")
        b1 = c2.number_input("Topological optimisation budget (one-for-one)",
                             min_value=1, value=CA.DEFAULT_CONFIG["budget_one_for_one"],
                             step=1000, key="canonical_budget_one")
        st.checkbox("Start from the saved reference selection (recommended)", value=True,
                    key="canonical_start_reference")
        st.checkbox("Extended cardinality-escape search (experimental)", value=False,
                    key="canonical_extended_escape")
        st.caption("The canonical optimiser is best-found, not a certified global "
                   "minimum-cardinality solver. Extended escape is not the validated default.")
    config = {
        "budget_two_for_one": int(b2),
        "budget_one_for_one": int(b1),
        "budget_deletion": None,
        "tolerance": CA.DEFAULT_CONFIG["tolerance"],
        "max_rounds": CA.DEFAULT_CONFIG["max_rounds"],
    }
    return terrain, seed, config, st.session_state.get("canonical_start_reference", True)


def run_canonical_mode():
    """Streamlit entry point for the canonical selection mode."""
    st.subheader(METHOD)
    st.caption(
        "Strict lexicographic objective: minimise selected axial lines, then doorway mean "
        "topological depth. Exact convex-space coverage, doorway coverage, connectivity, "
        "GF(2) winding rank and exact clearance (F1–F5) must all hold. No angular criterion.")
    controls = show_canonical_controls()
    if controls is None:
        return
    terrain, seed, config, start_ref = controls
    extended = st.session_state.get("canonical_extended_escape", False)

    try:
        case = CA.load_canonical_case(terrain, seed)
    except CA.CanonicalInputError as error:
        st.error(f"Required exact canonical inputs are unavailable: {error}")
        return
    except (OSError, KeyError, ValueError) as error:
        st.error(f"Could not load the saved exact canonical geometry: {error}")
        return

    key = CA.cache_key(case, config)
    state = _session()
    if key not in state["results"]:
        if st.button("▶ Run canonical lexicographic optimisation", type="primary",
                     key="run_canonical"):
            start = case.start_selection if start_ref else case.start_selection
            try:
                with st.spinner("Running the frozen lexicographic optimiser v1.0.0..."):
                    state["results"][key] = CA.optimise_case(
                        case, config=config, start_selection=start,
                        extended_escape=extended)
                state["errors"].pop(key, None)
            except (ValueError, RuntimeError) as error:
                state["errors"][key] = str(error)
                st.error(f"Canonical optimisation failed: {error}")
        else:
            st.info("Click **Run canonical lexicographic optimisation** to compute the "
                    "best-found canonical map for this configuration.")
            return

    if key in state["errors"]:
        st.error(state["errors"][key])
        return
    res = state["results"][key]

    cert = res["certificate"]
    metrics = res["metrics"]
    verdicts = res["verdicts"]

    # --- outputs ---
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Exact maximal convex regions", res["maximal_regions"])
    c2.metric("Axial candidates", res["axial_candidates"])
    c3.metric("Selected lines", res["final_cardinality"])
    c4.metric("Lines removed", res["lines_removed"])
    f1_5 = "PASS" if cert["feasible"] else "FAIL"
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("F1–F5", f1_5)
    m2.metric("Winding rank", f"{res['measured_winding_rank']}/{res['required_winding_rank']}")
    m3.metric("Doorway mean depth", f"{metrics['doorway_mean_depth']:.4f}")
    m4.metric("Internal axial mean depth", f"{metrics['conventional_internal_mean_depth']:.4f}")
    m5, m6, m7, m8 = st.columns(4)
    m5.metric("Graph diameter", metrics["graph_diameter"])
    m6.metric("Mean axial degree", f"{metrics['mean_axial_degree']:.3f}")
    m7.metric("Components", metrics["components"])
    m8.metric("Algorithm version", res["algorithm_version"])

    st.caption(
        f"Certified feasible: {verdicts['certified_feasible']} · "
        f"two-for-one search complete: {verdicts['two_for_one_search_complete']} · "
        f"two-for-one search budget-limited: {verdicts['two_for_one_search_budget_limited']} · "
        f"best-found: {verdicts['best_found']} · "
        f"proven globally optimal: {verdicts['proven_globally_optimal']}")
    st.caption(f"Cache key: {res['cache_key'][:16]}… · provider: {res['provenance']}")

    # --- map visualisation ---
    st.subheader("Canonical axial map")
    cc1, cc2, cc3, cc4 = st.columns(4)
    show_numbers = cc1.checkbox("Building numbers", value=True, key="canonical_numbers")
    show_regions = cc2.checkbox("Maximal convex spaces", value=True, key="canonical_regions")
    show_doors = cc3.checkbox("Doorways", value=False, key="canonical_doors")
    show_int = cc4.checkbox("Intersection markers", value=True, key="canonical_intersections")
    fig = render_map(case, res["final_selection"], show_numbers=show_numbers,
                     show_regions=show_regions, show_doors=show_doors,
                     show_intersections=show_int)
    st.pyplot(fig, width="content")

    # --- compare initial vs final ---
    st.subheader("Initial vs final selection")
    start_m = CA.topology_metrics(case, res["start_selection"])
    out_added = sorted(set(res["final_selection"]) - set(res["start_selection"]))
    out_removed = sorted(set(res["start_selection"]) - set(res["final_selection"]))
    pct = 100.0 * (res["start_cardinality"] - res["final_cardinality"]) / res["start_cardinality"]
    st.table([
        {"map": "Initial (saved reference)", "lines": res["start_cardinality"],
         "doorway md": round(start_m["doorway_mean_depth"], 4)},
        {"map": "Final (canonical best-found)", "lines": res["final_cardinality"],
         "doorway md": round(metrics["doorway_mean_depth"], 4)},
    ])
    st.caption(f"Lines removed: {len(out_removed)} · lines added: {len(out_added)} · "
               f"cardinality reduction: {pct:.1f}% · doorway md change: "
               f"{metrics['doorway_mean_depth'] - start_m['doorway_mean_depth']:+.4f}")
    if out_removed or out_added:
        removed_segs = _segments(case, out_removed)
        added_segs = _segments(case, out_added)
        fig2 = render_map(case, res["final_selection"], show_numbers=True,
                          show_regions=False, show_doors=False, show_intersections=False,
                          title=False, highlight_segments=removed_segs, highlight_color="#1f77b4")
        ax = fig2.axes[0]
        ax.add_collection(LineCollection(added_segs, colors="#2ca02c", linewidths=1.8, zorder=6))
        ax.set_title("Line-change overlay (blue = removed from start, green = added)",
                     loc="left", fontsize=9)
        st.pyplot(fig2, width="content")

    with st.expander("Provenance and configuration"):
        st.json({"algorithm_version": res["algorithm_version"],
                 "certifier_version": res["certifier_version"],
                 "config": res["config"], "fingerprints": res["fingerprints"],
                 "optimality_qualification": res["optimality_qualification"],
                 "history": res["history"]})
    return res
