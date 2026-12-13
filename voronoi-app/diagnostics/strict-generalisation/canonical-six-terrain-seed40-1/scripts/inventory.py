"""Phase A -- input inventory + identity verification for the four target terrains."""
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
sys.path.insert(0, str(HERE))

import terrain_inputs as TI
from voronoi_app.exact_enumeration import exact_pool_from_dict

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
TARGETS = ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]


def inventory_one(terrain):
    inputs, prov = TI.load_terrain(terrain)
    settlement = inputs["settlement"]
    topology = inputs["topology"]
    candidates = inputs["candidates"]
    pool = exact_pool_from_dict(candidates["pool"])
    pool_rows = [(str(l.start), str(l.end)) for l in pool.candidates]
    tk = topology["topology"]
    return {
        "terrain": terrain,
        "records_dir": prov["records_dir"],
        "record_ids": prov["record_ids"],
        "journal_sha256": prov["journal_sha256"],
        "configuration": {k: settlement.get("configuration", {}).get(k) for k in
                          ("terrain_provider", "seed", "aggregation_strategy", "grid_generator",
                           "canvas_size", "grid_params", "terrain_params")},
        "settlement": {
            "polygons_wkb_sha256": TI.settlement_fingerprint(inputs),
            "cells": len(settlement["polygons_wkb"]),
            "doors": len(settlement.get("doors", [])),
        },
        "topology": {
            "required_circulation_rank": tk.get("required_circulation_rank"),
            "occupied_blocks": len(tk.get("occupied_blocks", [])),
            "internal_blocks": len(tk.get("internal_blocks", [])),
            "main_open_cells": len(tk.get("main_open_cells", [])),
        },
        "candidates": {
            "pool_size": len(pool.candidates),
            "pool_fingerprint": TI.candidate_pool_fingerprint(inputs),
            "dedup_coords": len(set(pool_rows)),
            "duplicates": len(pool_rows) - len(set(pool_rows)),
            "regions_wkb_count": len(candidates.get("regions_wkb", {})),
            "regions_model": "float_regions_wkb (approx, non-canonical)",
            "all_clear": all(pool_rows.count(r) == 1 for r in set(pool_rows)),
        },
        "existing_exact_cover": None,
    }


def main():
    base_out = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
    inv = {"targets": {}, "reference": {}}
    for t in TARGETS:
        rec = inventory_one(t)
        # any exact cover already in this experiment's per-terrain work dir?
        covers = list((base_out / t / "work" / "cover").glob("*/cover.json"))
        if covers:
            c = json.loads(covers[0].read_text())
            rec["existing_exact_cover"] = {"key": c.get("key"), "ready": c.get("ready"),
                                           "n_regions": len(c.get("regions", {})),
                                           "enumeration_complete": c.get("enumeration_complete")}
        inv["targets"][t] = rec
    (base_out / "input-inventory.json").write_text(json.dumps(inv, indent=1))
    for t, r in inv["targets"].items():
        print(f"{t}: cands={r['candidates']['pool_size']} cars_sha={r['candidates']['pool_fingerprint'][:12]} "
              f"regions_wkb={r['candidates']['regions_wkb_count']} rank={r['topology']['required_circulation_rank']} "
              f"dups={r['candidates']['duplicates']} existing_cover={r['existing_exact_cover']}")


if __name__ == "__main__":
    main()
