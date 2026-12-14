import json, hashlib
from pathlib import Path
BASE=Path.home()/"Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data/strict-generalisation"
d=json.load(open(BASE/"cross-terrain-constructive-1/inputs.json"))
from voronoi_app.batch_methods import generate_settlement, derive_topology, fresh_exact_pool
from voronoi_app.batch_store import encode
def load(rec, rid): return json.loads((BASE/rec/"records"/rid/"output.json").read_text())
def poolfp(pool): return hashlib.sha256(encode(pool)).hexdigest()
for k in ["flat-42","ridge-42","converging_valleys-42"]:
    snap=d[k]; cfg=snap["configuration"]; refs={a:b["record"] for a,b in snap["records"].items()}
    exp=next(e for e in ['extended-terrain-1','facewise-1','pilot-1'] if (BASE/e/"records"/refs["settlement"]/"output.json").is_file())
    fs=load(exp,refs["settlement"]); ft=load(exp,refs["topology"]); fc=load(exp,refs["candidates"])
    rs=generate_settlement({},cfg).output
    settle_ok=json.dumps(sorted(fs["polygons_wkb"].items()))==json.dumps(sorted(rs["polygons_wkb"].items()))
    topo=derive_topology({"settlement":rs},{}).output
    topo_ok=json.dumps(sorted(topo["blocks_wkb"].items()))==json.dumps(sorted(ft["blocks_wkb"].items()))
    pool=fresh_exact_pool({"settlement":rs,"topology":topo},{}).output
    pool_ok=poolfp(pool["pool"])==poolfp(fc["pool"])
    print(f"{k}: settle={settle_ok} topo={topo_ok} pool_fp={pool_ok} {poolfp(pool['pool'])[:12]}/{poolfp(fc['pool'])[:12]}", flush=True)
