"""Checkpoint 2 (step 2) -- generate the exact global maximal convex cover for Hill 40
with the ORIGINAL canonical algorithm (directed face-extension crawler), resumable and
checkpointed.

Implementation notes (important):
  * `experiments.live_maximal_cover.advance_cover` rebuilds the crawler on every call and
    therefore loses the DFS continuation stack between calls when advancing many origins in
    one round. Called with a large budget that regeneration is amortised, but it cannot
    checkpoint mid-round. This driver instead runs the unmodified crawler in a long-lived
    session (crawler + Replay reused), writing checkpoint batches exactly like the original
    `Replay.batch`, resuming from the last batch file after interruption.
  * Uses `ExternalCommittedCrawler` + `Replay` unchanged (same algorithm/decisions as Flat 40).
  * Frozen settlement and candidate pool are never regenerated.
"""
import argparse
import gzip
import json
import os
import resource
import sys
import time
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.set_int_max_str_digits(0)

from shapely import from_wkb

import experiments.live_maximal_cover as live
from experiments.external_committed_crawler import ExternalCommittedCrawler
from experiments.flat40_oriented_crawler import Replay
from voronoi_app.batch_methods import _domain, derive_topology
from voronoi_app.batch_store import atomic_write, encode

DATA = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data/strict-generalisation"
XT = DATA / "cross-terrain-constructive-1"
FACEWISE = DATA / "facewise-1"
OUT = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
PX = OUT / "work" / "hill40-cover"


def facewise_snapshot():
    snap = json.loads((XT / "inputs.json").read_text())["hill-40"]
    refs = {k: v["record"] for k, v in snap["records"].items()}
    settlement = json.loads((FACEWISE / "records" / refs["settlement"] / "output.json").read_text())
    return settlement, {"source": "facewise-1", "record": refs["settlement"],
                        "journal_sha256": snap["journal_sha256"]}


def generated_snapshot():
    from voronoi_app.batch_methods import generate_settlement
    snap = json.loads((XT / "inputs.json").read_text())["hill-40"]
    out = generate_settlement({}, snap["configuration"]).output
    settlement = {k: out[k] for k in ("polygons_wkb", "building_labels", "dyad_open_cells", "doors")}
    target = OUT / "work" / "hill40-generated-settlement.json"
    target.write_text(json.dumps(settlement))
    return settlement, {"source": "generated-from-frozen-config", "path": str(target.relative_to(OUT))}


class SessionReplay(Replay):
    """Replay that runs many origins per call while checkpointing after each batch."""

    def __init__(self, crawler, occupied, out, batch_size=200):
        super().__init__(crawler, occupied, out)
        self.batch_size = batch_size

    def _saved(self, sign):
        directory = self.out / ("right" if sign == 1 else "left")
        previous = sorted(directory.glob("*.json.gz"))
        if previous:
            with gzip.open(previous[-1], "rb") as stream:
                return previous, json.load(stream)["after"]
        return previous, {"origin": 0, "stack": None, "popped": 0}

    def run(self, sign, max_seconds, reporter=None):
        starts = [t for h, t in self.crawler.starts() if h == sign]
        directory = self.out / ("right" if sign == 1 else "left")
        directory.mkdir(exist_ok=True)
        # Snapshot-safe backup of the last batch so a crash between write and parse is not fatal.
        previous, saved = self._saved(sign)
        i = saved["origin"]
        todo = self.load_stack(saved["stack"]) if saved["stack"] is not None else None
        t0 = time.time()
        last = None
        while i < len(starts) and time.time() - t0 < max_seconds:
            count = 0
            records = []
            while i < len(starts) and count < self.batch_size:
                for route, options, closed, rejections, pending in self.crawler.traverse(
                        starts[i], sign, self.occupied, todo):
                    outputs = []
                    for polygon, path in closed:
                        vertices = live.packed(polygon)
                        outputs.append({"id": _sha(encode(vertices))[:16], "vertices": vertices,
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
                        todo = pending
                        break
                else:
                    i += 1
                    todo = None
                    continue
                if not todo:
                    i += 1
                    todo = None
                break
            result = {"origin": i, "total_origins": len(starts),
                      "stack": self.save_stack(todo) if todo is not None else None,
                      "popped": saved["popped"] + count, "complete": i == len(starts)}
            if records:
                atomic_write(directory / f"{len(previous):06d}.json.gz",
                             gzip.compress(encode({"after": result, "records": records}), mtime=0))
                previous = sorted(directory.glob("*.json.gz"))
            saved = result
            last = result
            if reporter:
                reporter(sign, result, time.time() - t0)
            if result["complete"]:
                break
        return last if last is not None else saved


def _sha(b):
    from hashlib import sha256
    return sha256(b).hexdigest()


def run_basin(name, settlement, meta, max_seconds=600, batch_size=200):
    inputs = {"settlement": settlement}
    inputs["topology"] = derive_topology(inputs, {}).output
    _, occupied, domain, _ = _domain(inputs)
    if domain.geom_type != "Polygon" or domain.is_empty:
        raise SystemExit("directed crawler requires one connected polygonal domain")
    blocks = []
    for bname, wkb in sorted(inputs["topology"]["blocks_wkb"].items()):
        block = from_wkb(wkb)
        blocks.extend((bname, part) for part in getattr(block, "geoms", [block])
                      if part.geom_type == "Polygon")
    target = live.checkpoint_path(settlement, PX)
    target.mkdir(parents=True, exist_ok=True)
    t_build = time.time()
    crawler = ExternalCommittedCrawler(domain, blocks)
    build_s = time.time() - t_build
    replay = SessionReplay(crawler, occupied, target, batch_size=batch_size)
    log = []

    def reporter(sign, result, elapsed):
        log.append({"t": round(elapsed, 1), "sign": sign, "origin": result["origin"],
                    "total": result["total_origins"], "popped": result["popped"],
                    "complete": result["complete"],
                    "rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 0)})
        print(sign, result["origin"], "/", result["total_origins"], "popped", result["popped"],
              "complete", result["complete"], flush=True)

    t0 = time.time()
    # finish whichever side still has unprocessed origins, then the other
    right = replay.run(1, max_seconds, reporter)
    left = replay.run(-1, max_seconds, reporter)
    # recensus exactly like the original; census reads the batch files.
    polygons, progress, rejected = live.census(replay)
    done = all(p["complete"] for p in progress)
    record = {"key": target.name, "enumeration_complete": done, "ready": False,
              "progress": progress, "distinct": len(polygons), "rejected_transitions": rejected}
    if done:
        from experiments.flat40_convex_enlargement import Checker, edge_attempts, edges
        from experiments.flat40_directed_boundary import exact_coverage
        from experiments.flat40_enlarged_cover import blocked_facets
        from experiments.flat40_face_extension import points
        checker = Checker(domain, occupied)
        certified = {}
        unresolved = nonmaximal = 0
        for polygon in sorted(polygons):
            if not checker.witness([], polygon, independent=True):
                raise SystemExit("an accepted circuit failed independent geometry validation")
            proof = blocked_facets(checker, polygon)
            vertices = live.packed(polygon)
            if proof:
                certified[_sha(encode(vertices))] = {"vertices": vertices, "proof": proof}
            elif any((probe := edge_attempts(polygon, a, b, checker))
                     and checker.witness(polygon, points(probe), independent=True) for a, b in edges(polygon)):
                nonmaximal += 1
            else:
                unresolved += 1
        overlay = exact_coverage(domain, [points(row) for row in certified.values()])
        record.update(regions=certified, unresolved=unresolved, nonmaximal=nonmaximal,
                      maximum_overlap=max(map(int, overlay["area_by_count"])),
                      coverage=overlay["covered_percent"], uncovered_area=overlay["uncovered_area"],
                      ready=overlay["full_coverage"] and not unresolved)
    atomic_write(target / "cover.json", encode(record))
    return {"basin": name, "meta": meta, "key": target.name, "crawler_build_s": round(build_s, 1),
            "elapsed_s": round(time.time() - t0, 1), "enumeration_complete": done,
            "distinct": len(polygons), "rejected_transitions": rejected,
            "ready": record.get("ready"), "n_regions": len(record.get("regions", {})),
            "unresolved": record.get("unresolved"), "nonmaximal": record.get("nonmaximal"),
            "coverage": record.get("coverage"), "maximum_overlap": record.get("maximum_overlap"),
            "uncovered_area": record.get("uncovered_area"), "log": log[-5:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("basin", choices=["facewise", "generated"])
    ap.add_argument("--seconds", type=float, default=600)
    ap.add_argument("--batch", type=int, default=200)
    args = ap.parse_args()
    settlement, meta = facewise_snapshot() if args.basin == "facewise" else generated_snapshot()
    res = run_basin(args.basin, settlement, meta, args.seconds, args.batch)
    (OUT / "work" / f"hill40-cover-{args.basin}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "log"}, indent=1))


if __name__ == "__main__":
    main()
