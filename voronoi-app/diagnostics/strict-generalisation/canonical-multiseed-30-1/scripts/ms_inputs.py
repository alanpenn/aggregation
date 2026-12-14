"""Resolve frozen-or-regenerated settlement/topology/candidates for any (terrain, seed).

Provenance policy:
  * If the archive holds records for `<terrain>-<seed>` (seeds 40-45), load them unchanged.
  * Otherwise (seeds 7/101/202), regenerate deterministically from the FROZEN configuration
    using the frozen pipeline (settlement -> topology -> exact candidate pool). This is
    proven byte-identical to archived records for seed 42 (reproduction-compatibility.json).
The regenerated settlement/topology/candidates are persisted under the case dir for replay.
"""
import json
import os
from hashlib import sha256
from pathlib import Path

DATA_ROOT = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"
SG = DATA_ROOT / "strict-generalisation"
XT = SG / "cross-terrain-constructive-1"
EXP_DIRS = ("extended-terrain-1", "facewise-1", "pilot-1")

TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
CASE_TERRAIN_DIR = {
    "flat": "flat", "hill": "hill", "ridge": "ridge",
    "shoulder": "shoulder", "converging_valleys": "converging_valleys", "twin_peaks": "twin_peaks",
}


def _inputs_all():
    return json.loads((XT / "inputs.json").read_text())


def _locate(record_id):
    hits = [e for e in EXP_DIRS if (SG / e / "records" / record_id / "output.json").is_file()]
    return hits[0] if len(hits) == 1 else None


def frozen_config(terrain, seed):
    """Frozen configuration for a terrain+seed: prefer the archived seed-40 config (identical
    generator params across seeds) with the seed substituted; any seed value reproduces the
    same grid/terrain/aggregation parameters."""
    key = f"{terrain}-{seed}"
    d = _inputs_all()
    if key in d:
        return dict(d[key]["configuration"])
    base = dict(d[f"{terrain}-40"]["configuration"])
    base["seed"] = seed
    return base


def resolve(terrain, seed, case_dir):
    """Return (inputs dict, provenance dict). Persists regenerated inputs under case_dir."""
    key = f"{terrain}-{seed}"
    d = _inputs_all()
    if key in d:
        refs = {a: b["record"] for a, b in d[key]["records"].items()}
        dirs = {_locate(r) for r in refs.values()}
        if None not in dirs and len(dirs) == 1:
            exp = dirs.pop()
            def out(name):
                return json.loads((SG / exp / "records" / refs[name] / "output.json").read_text())
            inputs = {"settlement": out("settlement"), "topology": out("topology"),
                      "candidates": out("candidates"), "analysis": out("analysis")}
            return inputs, {"source": "frozen-archive", "records_dir": exp, "record_ids": refs,
                            "terrain": terrain, "seed": seed}
    # regenerate deterministically from the frozen configuration
    from voronoi_app.batch_methods import generate_settlement, derive_topology, fresh_exact_pool
    cfg = frozen_config(terrain, seed)
    settlement = generate_settlement({}, cfg).output
    topology = derive_topology({"settlement": settlement}, {}).output
    candidates = fresh_exact_pool({"settlement": settlement, "topology": topology}, {}).output
    inputs = {"settlement": settlement, "topology": topology, "candidates": candidates,
              "analysis": None, "configuration": cfg}
    case_dir.mkdir(parents=True, exist_ok=True)
    persisted = case_dir / "regenerated-inputs"
    persisted.mkdir(exist_ok=True)
    for name in ("settlement", "topology", "candidates"):
        (persisted / f"{name}.json").write_text(json.dumps(inputs[name]))
    return inputs, {"source": "regenerated-from-frozen-config", "configuration": cfg,
                    "persisted": str(persisted.relative_to(case_dir)), "terrain": terrain, "seed": seed}


def settlement_fingerprint(inputs):
    cells = inputs["settlement"]["polygons_wkb"]
    return sha256(json.dumps(sorted(cells.items()), default=str).encode()).hexdigest()


def candidate_pool_fingerprint(inputs):
    from voronoi_app.batch_store import encode
    return sha256(encode(inputs["candidates"]["pool"])).hexdigest()
