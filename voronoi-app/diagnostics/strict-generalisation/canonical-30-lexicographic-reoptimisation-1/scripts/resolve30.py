"""Unified resolver for the 30 canonical configurations (Phase II).

Resolves, for every (terrain, seed), a canonical exact F1-F5 problem, its fingerprint pair, and
the preserved best available topologically optimised selection (NOT the compact map):
  * 24 non-seed-40 cases -> canonical-multiseed-30-1 (ms_inputs.resolve + canonical_problem)
  * 4 seed-40 terrains (ridge, shoulder, converging_valleys, twin_peaks) -> seed-40 references
  * flat-40 -> completed supplementary 28-line optimised map (flat40-topological-completion-1)
  * hill-40 -> historical 32-line optimised reference (hill40-topological-results.json)

No geometry, convex spaces or candidate pools are regenerated.
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
MS = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"
OPT = Path(ROOT) / "diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/scripts"
S40 = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
for p in (str(MS / "scripts"), str(REST), str(OPT), str(S40 / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 40, 42, 101, 202]
ALL_CASES = [(t, s) for t in TERRAINS for s in SEEDS]

HILL_COVER = (REST.parent / "work/hill40-cover/"
              "a30e073331c3b3d636d325e22ee1fec0b15858c0b67b5e90fc27629e011a44b2/cover.json")
FLAT_OPT_JSON = Path(ROOT) / "diagnostics/strict-generalisation/flat40-topological-completion-1/optimised-selection.json"
FLAT_REF_REGION = Path(ROOT) / "research/flat40/maximal-regions.json"


def _hash_file(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def resolve_case(terrain, seed):
    """Return (P, fps, start_selection, meta). meta records provenance + hashes."""
    import canonical_core_restored as core
    key = f"{terrain}-{seed}"

    if seed == 40 and terrain == "hill":
        P = core.canonical_hill40_problem(str(HILL_COVER))
        fps = {"settlement_fp": core.settlement_fingerprint(P),
               "candidate_fp": core.candidate_pool_fingerprint(P)}
        top = json.load(open(REST.parent / "hill40-topological-results.json"))
        sel = top["optimised"]["selection"]
        return P, fps, sel, {
            "source": "hill40-historical-optimised-32",
            "cover": str(HILL_COVER.relative_to(ROOT)),
            "cover_sha256": _hash_file(HILL_COVER),
            "reference_file": "diagnostics/strict-generalisation/canonical-axial-restoration-1/hill40-topological-results.json"}

    if seed == 40 and terrain == "flat":
        P = core.canonical_flat40_problem()
        fps = {"settlement_fp": core.settlement_fingerprint(P),
               "candidate_fp": core.candidate_pool_fingerprint(P)}
        sel = json.load(open(FLAT_OPT_JSON))["selection"]
        return P, fps, sel, {
            "source": "flat40-supplementary-optimised-28",
            "cover": "research/flat40/maximal-regions.json",
            "cover_sha256": _hash_file(FLAT_REF_REGION),
            "reference_file": "diagnostics/strict-generalisation/flat40-topological-completion-1/optimised-selection.json"}

    if seed == 40:
        # seed-40 terrain reference (ridge/shoulder/converging_valleys/twin_peaks)
        import terrain_inputs as TI
        import canonical_problem as CP
        s40_dir = S40 / key
        covers = [c for c in (s40_dir / "work/cover").glob("*/cover.json")
                  if json.loads(c.read_text()).get("enumeration_complete")]
        inputs, prov = TI.load_terrain(key)
        P = CP.canonical_terrain_problem(key, str(covers[0]), inputs)
        fps = {"settlement_fp": TI.settlement_fingerprint(inputs),
               "candidate_fp": TI.candidate_pool_fingerprint(inputs)}
        top = json.load(open(s40_dir / "topological-results.json"))
        sel = top["optimised"]["selection"]
        return P, fps, sel, {"source": "seed40-reference-optimised",
                             "cover": str(covers[0].relative_to(ROOT)),
                             "cover_sha256": _hash_file(covers[0]),
                             "reference_file": str((s40_dir / "topological-results.json").relative_to(ROOT))}

    # 24 non-seed-40 cases
    import ms_inputs as MI
    import canonical_problem as CP
    case = MS / key
    covers = [c for c in (case / "work/cover").glob("*/cover.json")
              if json.loads(c.read_text()).get("enumeration_complete")]
    inputs, prov = MI.resolve(terrain, seed, case)
    P = CP.canonical_terrain_problem(key, str(covers[0]), inputs)
    fps = {"settlement_fp": MI.settlement_fingerprint(inputs),
           "candidate_fp": MI.candidate_pool_fingerprint(inputs)}
    top = json.load(open(case / "topological-results.json"))
    sel = top["optimised"]["selection"]
    return P, fps, sel, {"source": f"multiseed-{prov['source']}",
                         "cover": str(covers[0].relative_to(ROOT)),
                         "cover_sha256": _hash_file(covers[0]),
                         "reference_file": str((case / "topological-results.json").relative_to(ROOT))}


if __name__ == "__main__":
    # sanity: count cases resolvable
    n = 0
    for (t, s) in ALL_CASES:
        n += 1
    print("cases", n)
