"""Resolve frozen seed-40 terrain inputs (settlement/topology/candidates) from the
established iCloud research archive. NOTHING is regenerated; record IDs are resolved to
whichever experiment directory actually holds them (extended-terrain-1 or facewise-1)."""
import json
import os
from hashlib import sha256
from pathlib import Path

DATA_ROOT = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"
SG = DATA_ROOT / "strict-generalisation"
XT = SG / "cross-terrain-constructive-1"
EXP_DIRS = ("extended-terrain-1", "facewise-1", "pilot-1")


def _inputs_all():
    return json.loads((XT / "inputs.json").read_text())


def locate_records_dir(record_id):
    hits = [e for e in EXP_DIRS if (SG / e / "records" / record_id / "output.json").is_file()]
    if len(hits) != 1:
        raise FileNotFoundError(f"record {record_id} found in {hits!r}; expected exactly one")
    return hits[0]


def resolve_record_dir(terrain):
    snap = _inputs_all()[terrain]
    refs = {k: v["record"] for k, v in snap["records"].items()}
    dirs = {k: locate_records_dir(rid) for k, rid in refs.items()}
    unique = set(dirs.values())
    if len(unique) != 1:
        raise ValueError(f"{terrain} records span multiple dirs: {dirs}")
    return unique.pop(), refs, snap


def load_terrain(terrain):
    """Return (inputs dict, provenance dict). inputs = settlement/topology/candidates/analysis."""
    exp, refs, snap = resolve_record_dir(terrain)
    def out(rid):
        return json.loads((SG / exp / "records" / rid / "output.json").read_text())
    settlement = out(refs["settlement"])
    topology = out(refs["topology"])
    candidates = out(refs["candidates"])
    analysis = out(refs["analysis"])
    inputs = {"settlement": settlement, "topology": topology,
              "candidates": candidates, "analysis": analysis}
    prov = {"terrain": terrain, "records_dir": exp, "record_ids": refs,
            "journal_sha256": snap.get("journal_sha256"),
            "configuration": settlement.get("configuration"),
            "terrain_provider": settlement.get("configuration", {}).get("terrain_provider"),
            "seed": settlement.get("configuration", {}).get("seed")}
    return inputs, prov


def settlement_snapshot(settlement):
    """The minimal settlement dict the crawler needs (live_maximal_cover expects these keys)."""
    return {k: settlement[k] for k in ("polygons_wkb", "building_labels", "dyad_open_cells", "doors")}


def settlement_fingerprint(inputs):
    cells = inputs["settlement"]["polygons_wkb"]
    return sha256(json.dumps(sorted(cells.items()), default=str).encode()).hexdigest()


def candidate_pool_fingerprint(inputs):
    from voronoi_app.batch_store import encode
    return sha256(encode(inputs["candidates"]["pool"])).hexdigest()
