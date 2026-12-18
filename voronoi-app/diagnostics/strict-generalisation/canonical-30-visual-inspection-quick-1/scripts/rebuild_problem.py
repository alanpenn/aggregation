"""Efficient re-certification helper for the visual inspection.

Rebuilds the canonical F1-F5 problem for a case WITHOUT regenerating geometry:
  * multiseed-regenerated cases -> load persisted regenerated-inputs (fingerprints proven to
    match the saved Phase II result exactly)
  * all other cases -> resolve via the frozen archive (fast JSON reads)
Then re-certifies a saved final selection with certifier.evaluate.
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
for p in (
    ROOT,
    str(Path(ROOT) / "src"),
    str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1/scripts"),
    str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"),
    str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

import canonical_problem as CP
import ms_inputs as MI
import terrain_inputs as TI
import canonical_core_restored as core
import certifier
import topological_eval as TE

RES = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-lexicographic-reoptimisation-1/results"
MS_BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
S40_BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"


def build_problem(terrain, seed, saved):
    key = f"{terrain}-{seed}"
    src = saved["provenance"]["source"]
    cover_path = Path(ROOT) / saved["provenance"]["cover"]

    if src == "multiseed-regenerated-from-frozen-config":
        reg = MS_BASE / key / "regenerated-inputs"
        inputs = {
            "settlement": json.load(open(reg / "settlement.json")),
            "topology": json.load(open(reg / "topology.json")),
            "candidates": json.load(open(reg / "candidates.json")),
            "analysis": None,
        }
        P = CP.canonical_terrain_problem(key, str(cover_path), inputs)
        fps = {"settlement_fp": MI.settlement_fingerprint(inputs),
               "candidate_fp": MI.candidate_pool_fingerprint(inputs)}
        return P, fps

    if src == "multiseed-frozen-archive":
        inputs, _ = MI.resolve(terrain, seed, MS_BASE / key)
        P = CP.canonical_terrain_problem(key, str(cover_path), inputs)
        fps = {"settlement_fp": MI.settlement_fingerprint(inputs),
               "candidate_fp": MI.candidate_pool_fingerprint(inputs)}
        return P, fps

    if src == "seed40-reference-optimised":
        inputs, _ = TI.load_terrain(key)
        P = CP.canonical_terrain_problem(key, str(cover_path), inputs)
        fps = {"settlement_fp": TI.settlement_fingerprint(inputs),
               "candidate_fp": TI.candidate_pool_fingerprint(inputs)}
        return P, fps

    if src == "hill40-historical-optimised-32":
        P = core.canonical_hill40_problem(str(cover_path))
        fps = {"settlement_fp": core.settlement_fingerprint(P),
               "candidate_fp": core.candidate_pool_fingerprint(P)}
        return P, fps

    if src == "flat40-supplementary-optimised-28":
        P = core.canonical_flat40_problem()
        fps = {"settlement_fp": core.settlement_fingerprint(P),
               "candidate_fp": core.candidate_pool_fingerprint(P)}
        return P, fps
    raise ValueError(src)
