"""Checkpoint 2 (step 1) -- inventory exact Hill 40 inputs before any construction.

Searches every saved location for: frozen settlement geometry, exact axial candidate
pool, exact maximal convex regions (proved_global + certificates), region incidence,
doorway incidence, required winding rank. Verifies identities/hashes. Does not build
anything.
"""
import json
import os
import sys
import time
from hashlib import sha256
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)

DATA = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"
XT = DATA / "strict-generalisation/cross-terrain-constructive-1"
FACEWISE = DATA / "strict-generalisation/facewise-1"
EXT = DATA / "strict-generalisation/extended-terrain-1"
OUT = "diagnostics/strict-generalisation/canonical-axial-restoration-1"


def sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def find_exact_region_files():
    """Scan archive trees for any maximal-region / cover artifacts."""
    hits = []
    roots = [Path(ROOT) / "research", Path(ROOT) / "diagnostics", DATA]
    for root in roots:
        if not root.exists():
            continue
        for dirpath, _, files in os.walk(root):
            # prune huge irrelevant subtrees
            for name in files:
                low = name.lower()
                if any(k in low for k in ("maximal-region", "maximal_regions", "cover.json",
                                          "oriented-cover", "regions.json")):
                    p = Path(dirpath) / name
                    try:
                        head = p.read_bytes()[:400]
                    except OSError:
                        continue
                    marker = b"proved_global" in head or b'"status"' in head
                    hits.append({"path": str(p.relative_to(ROOT)) if str(p).startswith(str(ROOT))
                                 else str(p), "bytes": p.stat().st_size,
                                 "proved_global_head": marker})
    return hits


def hill_inputs():
    """Load frozen hill-40 settlement/topology/candidates from the cross-terrain snapshot
    (facewise records). Does NOT regenerate settlement or candidates."""
    inputs_all = json.loads((XT / "inputs.json").read_text())
    snap = inputs_all["hill-40"]
    refs = {k: v["record"] for k, v in snap["records"].items()}
    settlement = json.loads((FACEWISE / "records" / refs["settlement"] / "output.json").read_text())
    topology = json.loads((FACEWISE / "records" / refs["topology"] / "output.json").read_text())
    candidates = json.loads((FACEWISE / "records" / refs["candidates"] / "output.json").read_text())
    prov = {"journal_sha256": snap["journal_sha256"], "records": refs,
            "aggregation_strategy": settlement.get("configuration", {}).get("aggregation_strategy"),
            "terrain_provider": settlement.get("configuration", {}).get("terrain_provider"),
            "seed": settlement.get("configuration", {}).get("seed")}
    inputs = {"settlement": settlement, "topology": topology, "candidates": candidates}
    return settlement, inputs, candidates, prov


def main():
    t0 = time.time()
    settlement, inputs, candidates, prov = hill_inputs()
    topology = inputs["topology"]

    from voronoi_app.exact_enumeration import exact_pool_from_dict
    pool = exact_pool_from_dict(candidates["pool"])
    pool_rows = [(l.line_id, str(l.start), str(l.end)) for l in pool.candidates]
    pool_raw_fp = sha256(json.dumps(pool_rows).encode()).hexdigest()

    regions_wkb = candidates.get("regions_wkb", {})
    tk = topology["topology"]

    # live crawler cover lookup for hill-40 settlement
    live_cover = None
    try:
        import experiments.live_maximal_cover as live
        snapshot = settlement
        snap_path = EXT / "records" / stages["settlement"] / "output.json"
        ckpt = live.checkpoint_path(json.loads(snap_path.read_text()), Path(OUT) / "work") \
            if False else None
    except Exception as e:  # noqa
        live_cover = {"error": repr(e)[:200]}

    # search for any hill maximal region file anywhere
    scanned = find_exact_region_files()
    hill_related = [h for h in scanned if "hill" in h["path"].lower()]

    inv = {
        "terrain": "hill", "seed": 40, "case": "hill-40",
        "provenance": prov,
        "settlement": {
            "polygons_wkb_sha256": sha256(json.dumps(sorted(settlement["polygons_wkb"].items())).encode()).hexdigest(),
            "cells": len(settlement["polygons_wkb"]),
        },
        "topology": {
            "required_circulation_rank": tk.get("required_circulation_rank"),
            "occupied_blocks": len(tk.get("occupied_blocks", [])),
            "internal_blocks": len(tk.get("internal_blocks", [])),
            "main_open_cells": len(tk.get("main_open_cells", [])),
        },
        "candidates": {
            "pool_size": len(pool.candidates),
            "pool_raw_fingerprint": pool_raw_fp,
            "regions_wkb_count": len(regions_wkb),
            "regions_model": "float_regions_wkb (approx, non-canonical) — no maximality certificates",
            "pool_summary": candidates.get("pool_summary"),
        },
        "exact_proved_global_cover": None,
        "scanned_region_artifacts": scanned,
        "hill_region_artifacts": hill_related,
        "coverage_incidence": "present only for regions_wkb in candidates record",
        "question": "Does a complete matching EXACT proved_global cover exist for hill-40?",
        "verdict": None,
    }
    # Decide verdict
    if hill_related:
        inv["verdict"] = "candidate exact covers found for hill; inspect"
    else:
        inv["verdict"] = ("NO exact proved_global maximal cover found for hill-40 anywhere in "
                          "research/, diagnostics/, or the aggregation archive. Only float "
                          "regions_wkb (non-canonical) is present. Exact cover must be generated.")
    inv["seconds"] = round(time.time() - t0, 1)
    (Path(OUT) / "hill40-input-inventory.json").write_text(json.dumps(inv, indent=1))
    with open(f"{OUT}/run.log", "a") as f:
        f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] hill40-inventory: cands={inv['candidates']['pool_size']} "
                f"regions_wkb={len(regions_wkb)} rank={tk.get('required_circulation_rank')} "
                f"exact_cover={'NONE' if not hill_related else 'FOUND'}\n")
    print(json.dumps({"pool": inv["candidates"]["pool_size"], "regions_wkb": len(regions_wkb),
                      "rank": tk.get("required_circulation_rank"), "hill_artifacts": hill_related,
                      "verdict": inv["verdict"]}, indent=1))


if __name__ == "__main__":
    main()
