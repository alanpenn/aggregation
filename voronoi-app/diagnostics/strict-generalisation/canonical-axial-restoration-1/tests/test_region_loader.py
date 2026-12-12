"""Region-model identity tests: canonical loaders never accept approximate geometry.

Run:  .venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-axial-restoration-1/tests -q
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"))
os.chdir(ROOT)

import pytest

import canonical_core_restored as core

DATA = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"
FACE = DATA / "strict-generalisation/facewise-1"
XT = DATA / "strict-generalisation/cross-terrain-constructive-1"


def test_exact_loader_accepts_flat40_canonical():
    regions, rings, meta = core.load_exact_maximal_regions("research/flat40/maximal-regions.json")
    assert meta["model"] == core.REGION_MODEL_EXACT
    assert len(regions) == 596 == len(rings)
    assert meta["region_count"] == 596


def test_exact_loader_rejects_nonmaximal_region(tmp_path):
    """A region with a non-null enlargement witness is not proved_global and must be rejected."""
    src = json.loads(Path("research/flat40/maximal-regions.json").read_text())
    key = next(iter(src["regions"]))
    src["regions"][key]["maximality"]["enlargement"] = {"witness": "enlarged"}
    p = tmp_path / "bad-regions.json"
    p.write_text(json.dumps(src))
    with pytest.raises(core.CanonicalInputError):
        core.load_exact_maximal_regions(str(p))


def test_canonical_terrain_problem_without_exact_cover_fails():
    """canonical_terrain_problem must refuse (not silently fall back to float regions_wkb)."""
    refs = {k: v["record"] for k, v in json.loads((XT / "inputs.json").read_text())["hill-40"]["records"].items()}
    # sanity: float cover exists in the archive
    cand = json.loads((FACE / "records" / refs["candidates"] / "output.json").read_text())
    assert len(cand["regions_wkb"]) == 270
    with pytest.raises(core.CanonicalInputError):
        core.canonical_terrain_problem("hill-40", exact_regions_path=None)


def test_float_loader_is_flagged_noncanonical():
    regions, meta = core.load_float_regions_wkb({"0": [["0", "0"], ["1", "0"], ["1", "1"], ["0", "0"]]})
    assert meta["model"] == core.REGION_MODEL_FLOAT
    with pytest.raises(core.CanonicalInputError):
        core._require_exact(meta)
