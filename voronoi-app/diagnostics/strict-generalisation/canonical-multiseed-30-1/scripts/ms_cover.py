"""Exact global maximal convex cover for any (terrain, seed) using the ORIGINAL directed
face-extension crawler (ExternalCommittedCrawler + SessionReplay), checkpointed per batch.
Inputs come from ms_inputs.resolve (frozen-or-regenerated). Writes cover.json under the case
dir's work/cover/<key>/ (canonical proved_global layout)."""
import argparse
import gzip
import json
import os
import resource
import sys
import time
from hashlib import sha256
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.set_int_max_str_digits(0)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1/scripts"
sys.path.insert(0, str(HERE))

from shapely import from_wkb

import experiments.live_maximal_cover as live
from experiments.external_committed_crawler import ExternalCommittedCrawler
from experiments.flat40_oriented_crawler import Replay
from voronoi_app.batch_methods import _domain, derive_topology
from voronoi_app.batch_store import atomic_write, encode
import ms_inputs as MI

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"


class SessionReplay(Replay):
    def __init__(self, crawler, occupied, out, batch_size=150):
        super().__init__(crawler, occupied, out)
        self.batch_size = batch_size

    def _saved(self, sign):
        directory = self.out / ("right" if sign == 1 else "left")
        previous = sorted(directory.glob("*.json.gz"))
        if previous:
            with gzip.open(previous[-1], "rb") as f:
                return previous, json.load(f)["after"]
        return previous, {"origin": 0, "stack": None, "popped": 0}

    def run(self, sign, max_seconds, reporter=None):
        starts = [t for h, t in self.crawler.starts() if h == sign]
        directory = self.out / ("right" if sign == 1 else "left")
        directory.mkdir(exist_ok=True)
        previous, saved = self._saved(sign)
        i = saved["origin"]
        todo = self.load_stack(saved["stack"]) if saved["stack"] is not None else None
        t0 = time.time(); last = None
        while i < len(starts) and time.time() - t0 < max_seconds:
            count = 0; records = []
            while i < len(starts) and count < self.batch_size:
                for route, options, closed, rejections, pending in self.crawler.traverse(
                        starts[i], sign, self.occupied, todo):
                    outputs = []
                    for polygon, path in closed:
                        vertices = live.packed(polygon)
                        outputs.append({"id": sha256(encode(vertices)).hexdigest()[:16], "vertices": vertices,
                                        "points": path["points"],
                                        "turns_at_extensions": sum(t[2] == "turn_towards_originating_face"
                                                                   for t in path["transitions"]),
                                        "transitions": [[self.ids[a], self.ids[b], action, self.encode_options(opts)]
                                                        for a, b, action, opts in path["transitions"]]})
                    records.append({"origin": i, "path": [self.ids[t] for t in route],
                                    "outgoing": self.encode_options(options), "closed": outputs,
                                    "rejections": dict(rejections)})
                    count += 1
                    if count >= self.batch_size:
                        todo = pending; break
                else:
                    i += 1; todo = None; continue
                if not todo:
                    i += 1; todo = None
                break
            result = {"origin": i, "total_origins": len(starts),
                      "stack": self.save_stack(todo) if todo is not None else None,
                      "popped": saved["popped"] + count, "complete": i == len(starts)}
            if records:
                atomic_write(directory / f"{len(previous):06d}.json.gz",
                             gzip.compress(encode({"after": result, "records": records}), mtime=0))
                previous = sorted(directory.glob("*.json.gz"))
            saved = result; last = result
            if reporter: reporter(sign, result, time.time() - t0)
            if result["complete"]:
                break
        return last if last is not None else saved


def build(settlement):
    inputs = {"settlement": settlement}
    inputs["topology"] = derive_topology(inputs, {}).output
    _, occupied, domain, _ = _domain(inputs)
    if domain.geom_type != "Polygon" or domain.is_empty:
        raise SystemExit("directed crawler requires one connected polygonal domain")
    blocks = []
    for bname, wkb in sorted(inputs["topology"]["blocks_wkb"].items()):
        b = from_wkb(wkb)
        blocks.extend((bname, p) for p in getattr(b, "geoms", [b]) if p.geom_type == "Polygon")
    return ExternalCommittedCrawler(domain, blocks), occupied, domain


def certify(polygons, domain, occupied):
    from experiments.flat40_convex_enlargement import Checker, edge_attempts, edges
    from experiments.flat40_directed_boundary import exact_coverage
    from experiments.flat40_enlarged_cover import blocked_facets
    from experiments.flat40_face_extension import points
    checker = Checker(domain, occupied)
    certified = {}; unresolved = nonmaximal = 0
    for polygon in sorted(polygons):
        if not checker.witness([], polygon, independent=True):
            raise SystemExit("accepted circuit failed independent geometry validation")
        proof = blocked_facets(checker, polygon)
        vertices = live.packed(polygon)
        if proof:
            certified[sha256(encode(vertices)).hexdigest()] = {"vertices": vertices, "proof": proof}
        elif any((probe := edge_attempts(polygon, a, b, checker))
                 and checker.witness(polygon, points(probe), independent=True) for a, b in edges(polygon)):
            nonmaximal += 1
        else:
            unresolved += 1
    overlay = exact_coverage(domain, [points(r) for r in certified.values()])
    return {"regions": certified, "unresolved": unresolved, "nonmaximal": nonmaximal,
            "maximum_overlap": max(map(int, overlay["area_by_count"])),
            "coverage": overlay["covered_percent"], "uncovered_area": overlay["uncovered_area"],
            "full_coverage": overlay["full_coverage"]}


def run_case(terrain, seed, max_seconds=100000, batch=150):
    case = BASE / f"{terrain}-{seed}"
    case.mkdir(parents=True, exist_ok=True)
    inputs, prov = MI.resolve(terrain, seed, case)
    settlement = {k: inputs["settlement"][k] for k in ("polygons_wkb", "building_labels", "dyad_open_cells", "doors")}
    crawler, occupied, domain = build(settlement)
    target = live.checkpoint_path(settlement, case / "work" / "cover")
    target.mkdir(parents=True, exist_ok=True)

    def reporter(sign, result, elapsed):
        line = (f"[{time.strftime('%H:%M:%S')}] {terrain}-{seed} sign={sign} origin={result['origin']}/"
                f"{result['total_origins']} popped={result['popped']} complete={result['complete']} "
                f"rssMiB={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024}")
        print(line, flush=True)
        with open(case / "run.log", "a") as f:
            f.write(line + "\n")

    replay = SessionReplay(crawler, occupied, target, batch_size=batch)
    replay.run(1, max_seconds, reporter)
    replay.run(-1, max_seconds, reporter)
    polygons, progress, rejected = live.census(replay)
    done = all(p["complete"] for p in progress)
    rec = {"key": target.name, "terrain": terrain, "seed": seed, "enumeration_complete": done,
           "ready": False, "distinct": len(polygons), "rejected_transitions": rejected,
           "provenance": prov["source"]}
    if done:
        c = certify(polygons, domain, occupied); rec.update(c); rec["ready"] = c["full_coverage"] and not c["unresolved"]
    atomic_write(target / "cover.json", encode(rec))
    summary = {"terrain": terrain, "seed": seed, "key": target.name, "enumeration_complete": done,
               "regions": len(rec.get("regions", {})), "coverage": rec.get("coverage"),
               "unresolved": rec.get("unresolved"), "nonmaximal": rec.get("nonmaximal"),
               "maximum_overlap": rec.get("maximum_overlap"), "rejected_transitions": rejected,
               "ready": rec["ready"], "provenance": prov["source"]}
    (case / "cover-summary.json").write_text(json.dumps(summary, indent=1))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("terrain"); ap.add_argument("seed", type=int)
    ap.add_argument("--seconds", type=float, default=100000); ap.add_argument("--batch", type=int, default=150)
    a = ap.parse_args()
    print(json.dumps(run_case(a.terrain, a.seed, a.seconds, a.batch), indent=1))
