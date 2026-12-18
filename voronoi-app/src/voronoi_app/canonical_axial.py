"""Shared adapter for the frozen canonical axial-map optimiser v1.0.0.

This is the single integration point between the Streamlit application and the validated
research implementation. It does NOT re-implement any optimisation logic: it imports the
frozen diagnostics modules directly and translates existing saved canonical geometry into
the authoritative canonical F1-F5 problem representation.

Canonical objective (unchanged): strict lexicographic
  min (selected_line_count, doorway_mean_topological_depth), no angular criterion.

Exact geometry only: exact proved_global maximal convex-space covers, exact admissible axial
candidate pools, the exact F1-F5 certifier (certifier.evaluate) and the exact circulation
winding rank. Approximate convex-space input is refused (CanonicalInputError).
"""
from __future__ import annotations

import json
import sys
from hashlib import sha256
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
_SG = REPO_ROOT / "diagnostics" / "strict-generalisation"
_DIAG_PATHS = (
    _SG / "canonical-lexicographic-optimizer-1" / "scripts",
    _SG / "canonical-axial-restoration-1" / "scripts",
    _SG / "canonical-multiseed-30-1" / "scripts",
    _SG / "canonical-six-terrain-seed40-1" / "scripts",
    _SG / "canonical-30-lexicographic-reoptimisation-1" / "scripts",
)
for _p in (str(REPO_ROOT), str(REPO_ROOT / "src"), *map(str, _DIAG_PATHS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# --- authoritative frozen implementation (imported, never re-written) ---
from canonical_lexicographic_optimizer import (  # noqa: E402
    ALGORITHM_VERSION, LexicographicOptimizer, SearchStats,
)
import certifier as _certifier  # noqa: E402
import topological_eval as _topological_eval  # noqa: E402
import canonical_core_restored as _core  # noqa: E402

TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 40, 42, 101, 202]

# v1.0.0 defaults (the validated configuration).
DEFAULT_CONFIG = {
    "budget_two_for_one": 80000,
    "budget_one_for_one": 80000,
    "budget_deletion": None,
    "tolerance": 1e-12,
    "max_rounds": 100,
}

CERTIFIER_VERSION = _certifier.VALIDATOR_VERSION  # canonical-f1f5-certifier-1.0.0


class CanonicalInputError(RuntimeError):
    """Raised when the exact canonical inputs for a configuration are unavailable."""


class CanonicalCase:
    """A resolved canonical F1-F5 problem for one (terrain, seed) configuration."""

    def __init__(self, terrain, seed, problem, fps, start_selection, provenance):
        self.terrain = terrain
        self.seed = seed
        self.problem = problem
        self.fps = fps
        self.start_selection = list(start_selection)
        self.provenance = provenance
        self.region_set_fp = _core.region_set_fingerprint(problem)
        self.fingerprints = {
            "settlement_fp": fps["settlement_fp"],
            "candidate_fp": fps["candidate_fp"],
            "exact_convex_region_set": self.region_set_fp,
        }

    @property
    def key(self):
        return f"{self.terrain}-{self.seed}"

    def summary(self):
        return {
            "terrain": self.terrain, "seed": self.seed,
            "exact_maximal_regions": len(self.problem.regions),
            "axial_candidates": len(self.problem.lines),
            "required_winding_rank": int(self.problem.required),
            "start_selection_lines": len(self.start_selection),
            "provenance": self.provenance,
            "fingerprints": self.fingerprints,
        }


def _fh(p):
    h = sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _multiseed_case(terrain, seed):
    """Build the canonical problem for a non-seed-40 / seed-40 reference configuration."""
    import canonical_problem as CP
    import ms_inputs as MI
    key = f"{terrain}-{seed}"
    ms_base = _SG / "canonical-multiseed-30-1"
    case = ms_base / key
    covers = [c for c in (case / "work" / "cover").glob("*/cover.json")
              if json.loads(c.read_text()).get("enumeration_complete")]
    if not covers:
        raise CanonicalInputError(
            f"{key}: no complete exact proved_global convex-space cover "
            f"(expected under {case}/work/cover).")
    # Reuse the persisted regenerated inputs when present (no geometry regeneration).
    reg = case / "regenerated-inputs"
    if reg.is_dir() and (reg / "settlement.json").exists():
        inputs = {
            "settlement": json.loads((reg / "settlement.json").read_text()),
            "topology": json.loads((reg / "topology.json").read_text()),
            "candidates": json.loads((reg / "candidates.json").read_text()),
            "analysis": None,
        }
        prov_source = "multiseed-regenerated-inputs"
    else:
        inputs, prov = MI.resolve(terrain, seed, case)
        prov_source = f"multiseed-{prov['source']}"
    P = CP.canonical_terrain_problem(key, str(covers[0]), inputs)
    fps = {"settlement_fp": MI.settlement_fingerprint(inputs),
           "candidate_fp": MI.candidate_pool_fingerprint(inputs)}
    top = json.loads((case / "topological-results.json").read_text())
    sel = top["optimised"]["selection"]
    return P, fps, sel, {
        "source": prov_source,
        "cover": str(covers[0].relative_to(REPO_ROOT)),
        "cover_sha256": _fh(covers[0]),
        "reference_file": str((case / "topological-results.json").relative_to(REPO_ROOT)),
    }


def _hill40_case():
    cover = (_SG / "canonical-axial-restoration-1" / "work" / "hill40-cover" /
             "a30e073331c3b3d636d325e22ee1fec0b15858c0b67b5e90fc27629e011a44b2" / "cover.json")
    if not cover.exists():
        raise CanonicalInputError(f"hill-40: exact cover unavailable at {cover}")
    P = _core.canonical_hill40_problem(str(cover))
    fps = {"settlement_fp": _core.settlement_fingerprint(P),
           "candidate_fp": _core.candidate_pool_fingerprint(P)}
    top = json.loads((_SG / "canonical-axial-restoration-1" / "hill40-topological-results.json").read_text())
    sel = top["optimised"]["selection"]
    return P, fps, sel, {
        "source": "hill40-historical-optimised-32",
        "cover": str(cover.relative_to(REPO_ROOT)),
        "cover_sha256": _fh(cover),
    }


def _flat40_case():
    P = _core.canonical_flat40_problem()
    fps = {"settlement_fp": _core.settlement_fingerprint(P),
           "candidate_fp": _core.candidate_pool_fingerprint(P)}
    sel_json = _SG / "flat40-topological-completion-1" / "optimised-selection.json"
    sel = json.loads(sel_json.read_text())["selection"]
    return P, fps, sel, {
        "source": "flat40-supplementary-optimised-28",
        "cover": "research/flat40/maximal-regions.json",
        "cover_sha256": _fh(REPO_ROOT / "research" / "flat40" / "maximal-regions.json"),
    }


def _seed40_terrain_case(terrain):
    import canonical_problem as CP
    import terrain_inputs as TI
    key = f"{terrain}-40"
    s40 = _SG / "canonical-six-terrain-seed40-1" / key
    covers = [c for c in (s40 / "work" / "cover").glob("*/cover.json")
              if json.loads(c.read_text()).get("enumeration_complete")]
    if not covers:
        raise CanonicalInputError(f"{key}: no complete exact convex-space cover under {s40}")
    inputs, _ = TI.load_terrain(key)
    P = CP.canonical_terrain_problem(key, str(covers[0]), inputs)
    fps = {"settlement_fp": TI.settlement_fingerprint(inputs),
           "candidate_fp": TI.candidate_pool_fingerprint(inputs)}
    top = json.loads((s40 / "topological-results.json").read_text())
    sel = top["optimised"]["selection"]
    return P, fps, sel, {
        "source": "seed40-reference-optimised",
        "cover": str(covers[0].relative_to(REPO_ROOT)),
        "cover_sha256": _fh(covers[0]),
    }


def case_available(terrain, seed):
    """True iff the saved exact canonical geometry files exist for (terrain, seed).

    Lightweight existence check only (does NOT build the canonical problem), so it is safe to
    call while populating a UI control.
    """
    if terrain not in TERRAINS or seed not in SEEDS:
        return False
    key = f"{terrain}-{seed}"
    if terrain == "hill" and seed == 40:
        cover = (_SG / "canonical-axial-restoration-1" / "work" / "hill40-cover" /
                 "a30e073331c3b3d636d325e22ee1fec0b15858c0b67b5e90fc27629e011a44b2" / "cover.json")
        return cover.exists() and (_SG / "canonical-axial-restoration-1" / "hill40-topological-results.json").exists()
    if terrain == "flat" and seed == 40:
        return ((_SG / "flat40-topological-completion-1" / "optimised-selection.json").exists()
                and (REPO_ROOT / "research" / "flat40" / "maximal-regions.json").exists())
    if seed == 40:
        s40 = _SG / "canonical-six-terrain-seed40-1" / key
        return (s40 / "topological-results.json").exists() and bool(
            list((s40 / "work" / "cover").glob("*/cover.json"))) if (s40 / "work" / "cover").exists() else False
    case = _SG / "canonical-multiseed-30-1" / key
    covers = (case / "work" / "cover")
    return (case / "topological-results.json").exists() and covers.exists() and bool(
        list(covers.glob("*/cover.json")))


def load_canonical_case(terrain, seed):
    """Resolve and build the exact canonical F1-F5 problem for a saved configuration."""
    if terrain not in TERRAINS or seed not in SEEDS:
        raise CanonicalInputError(f"unknown configuration {terrain}-{seed}")
    if terrain == "hill" and seed == 40:
        P, fps, sel, prov = _hill40_case()
    elif terrain == "flat" and seed == 40:
        P, fps, sel, prov = _flat40_case()
    elif seed == 40:
        P, fps, sel, prov = _seed40_terrain_case(terrain)
    else:
        P, fps, sel, prov = _multiseed_case(terrain, seed)
    return CanonicalCase(terrain, seed, P, fps, sel, prov)


def certify(case: CanonicalCase, selection):
    """Exact F1-F5 certification via the authoritative certifier."""
    return _certifier.evaluate(case.problem, sorted(selection), **case.fps)


def topology_metrics(case: CanonicalCase, selection):
    """Authoritative doorway/internal/diameter/degree metrics from topological_eval."""
    import networkx as nx
    sel = set(selection)
    md = _topological_eval.evaluate(case.problem, sel)
    adj = _topological_eval.axial_adjacency(case.problem, sel)
    degs = [len(adj[i]) for i in sel]
    sub = case.problem.graph.subgraph(sorted(sel))
    comps = nx.number_connected_components(sub) if sel else 0
    diam = 0
    for s_ in sel:
        d = nx.single_source_shortest_path_length(sub, s_)
        diam = max(diam, max(d.values()))
    dist = md["md_doorway_distribution"]
    zero = dist.get(0, dist.get("0", 0))
    pairs = md["md_doorway_pairs"]
    return {
        "selected_line_count": len(sel),
        "doorway_mean_depth": md["md_doorway"],
        "conventional_internal_mean_depth": md["md_internal"],
        "graph_diameter": diam,
        "mean_axial_degree": (sum(degs) / len(degs)) if degs else 0.0,
        "components": comps,
        "max_doorway_pair_depth": md["md_doorway_max"],
        "doorway_pairs": pairs,
        "unreachable_doorway_pairs": md["md_doorway_unreachable"],
        "zero_depth_doorway_pairs": zero,
        "zero_depth_proportion": (zero / pairs) if pairs else None,
        "doorway_pair_distribution": {str(k): v for k, v in dist.items()},
    }


def cache_key(case: CanonicalCase, config: dict) -> str:
    """Immutable-derived-data cache key: fingerprints + algorithm/evaluator versions + config.

    Never keyed on terrain/seed alone. Changing any input fingerprint, the algorithm version,
    the optimisation configuration or the evaluator version yields a different key.
    """
    payload = {
        "algorithm_version": ALGORITHM_VERSION,
        "certifier_version": CERTIFIER_VERSION,
        "settlement_fp": case.fps["settlement_fp"],
        "candidate_fp": case.fps["candidate_fp"],
        "exact_convex_region_set": case.region_set_fp,
        "config": {k: config.get(k, DEFAULT_CONFIG.get(k)) for k in sorted(DEFAULT_CONFIG)},
    }
    return sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def optimise_case(case: CanonicalCase, *, config=None, start_selection=None,
                  extended_escape=False):
    """Run the frozen lexicographic optimiser on a resolved canonical case.

    Returns a dict with the best-found selection, certificate, metrics, history, stats and a
    full metadata/provenance block (including whether the search was budget-limited and the
    optimality qualification). No state is written to disk.
    """
    cfg = dict(DEFAULT_CONFIG)
    if config:
        cfg.update({k: v for k, v in config.items() if k in DEFAULT_CONFIG})
    start = list(case.start_selection if start_selection is None else start_selection)
    opt = LexicographicOptimizer(
        case.problem, case.fps, _certifier, _topological_eval,
        budget_two_for_one=cfg["budget_two_for_one"],
        budget_one_for_one=cfg["budget_one_for_one"],
        budget_deletion=cfg["budget_deletion"],
        tolerance=cfg["tolerance"],
        max_rounds=cfg["max_rounds"],
    )
    result = opt.optimise(set(start))
    final_sel = result["selection"]
    cert = result["certificate"]
    metrics = topology_metrics(case, final_sel)
    stats = result["stats"]

    two_for_one_complete = not stats.get("two_for_one_budget_limited", False) and \
        not stats.get("budget_exhausted", False)
    verdicts = {
        "certified_feasible": bool(cert["feasible"]),
        "deletion_minimal": None,  # determined by the deletion pass; see history
        "two_for_one_search_complete": bool(two_for_one_complete),
        "two_for_one_search_budget_limited": bool(stats.get("budget_exhausted", False)),
        "best_found": True,
        "proven_globally_optimal": False,
    }
    return {
        "algorithm_version": result["algorithm_version"],
        "certifier_version": CERTIFIER_VERSION,
        "config": cfg,
        "extended_escape_enabled": bool(extended_escape),
        "start_selection": start,
        "start_cardinality": len(set(start)),
        "final_selection": final_sel,
        "final_cardinality": result["final_cardinality"],
        "maximal_regions": len(case.problem.regions),
        "axial_candidates": len(case.problem.lines),
        "lines_removed": len(set(start)) - result["final_cardinality"],
        "certificate": cert,
        "verdicts": verdicts,
        "required_winding_rank": cert["required_winding_rank"],
        "measured_winding_rank": cert["measured_winding_rank"],
        "metrics": metrics,
        "history": result["history"],
        "stats": stats,
        "fingerprints": case.fingerprints,
        "provenance": case.provenance,
        "cache_key": cache_key(case, cfg),
        "optimality_qualification": (
            "best-found; locally stationary under the tested one-for-one and restricted "
            "two-for-one neighbourhoods; NOT a proven global minimum-cardinality solver"),
    }
