"""Shared frozen-loading helpers for the open-space axial tangent audit."""
import json
from hashlib import sha256
from pathlib import Path

from shapely import from_wkb
from shapely.ops import unary_union

from voronoi_app.angular import LineClearance, _exact_point
from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.exact_enumeration import exact_pool_from_dict

DATA = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"
BASE = Path("diagnostics/strict-generalisation")
SELECTION = BASE / "flat40-maximal-convex-axial-selection-1"
MINIMUM = BASE / "flat40-maximal-convex-minimum-1"

RIDS = {
    "settlement": "4018f5772ba345e0b9e01dd74eb7c54c",
    "topology": "15069565a498424fba37ead5d5781a61",
    "candidates": "acdc6b9f652b4545b1b3a152a815911e",
    "analysis": "67b0189a86744ad3b8314d6437cfa9ef",
}
POOL_SHA = {
    "candidates": "de6ae457f10d0916ebaf61010af6dbf5ad3afb03db9fe67ae93319e41fd37874",
    "settlement": "83e13164a111a56ca4333940572a186b9d8c36ff7224cab246074ec10b9494f2",
    "topology": "0655a6a1a7a8aa09d15bc6221e67a6f7a89a9647cc84ba83f8ada8768d37ba26",
    "analysis": "2e13d2970751bcdb963884733c5d78a34b611c379b7fdcc0671f4911a6c03320",
}


def _load_output(name):
    rel = f"strict-generalisation/extended-terrain-1/records/{RIDS[name]}/output.json"
    raw = (DATA / rel).read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != POOL_SHA[name]:
        raise ValueError(f"Frozen {name} output hash mismatch: {digest}")
    return json.loads(raw)


def load_inputs():
    inputs = {name: _load_output(name) for name in RIDS}
    return inputs


def load_lines():
    pool = exact_pool_from_dict(_load_output("candidates")["pool"])
    return pool


def selected(label):
    names = {"31-H": "B-C-H", "31-S": "B-C-S", "34-H": "A-C-H", "34-S": "A-C-S"}
    if label in names or label in ("A-C-H", "A-C-S", "B-C-H", "B-C-S"):
        name = names.get(label, label)
        row = json.loads((SELECTION / f"{name}.json").read_bytes())
        return sorted(row["ids"]), row
    combined = json.loads((MINIMUM / "combined-results.json").read_bytes())["smaller"]
    best = [row for row in combined if len(set(row["ids"])) == 29]
    index = {"29-H": 0, "29-S": 1}[label]
    row = best[index]
    return sorted(row["ids"]), row


def domain(inputs):
    return _domain(inputs)


def clearance(inputs):
    opened, occupied, accessible, union = _domain(inputs)
    return LineClearance(accessible, union, original_obstacles=occupied.values()), accessible, union, occupied


def exact_point(values):
    return tuple(_exact_point(v) for v in values)
