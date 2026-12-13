"""Generate the exact global maximal convex cover for a seed-40 terrain with the ORIGINAL
canonical algorithm (directed face-extension crawler: ExternalCommittedCrawler + Replay).

Generalises the restoration's hill40_cover_generate.py to any terrain name. Resumable,
checkpointed per batch; frozen settlement is NEVER regenerated. Output cover.json uses the
canonical proved_global layout consumed by canonical_problem.load_exact_maximal_regions.
"""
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
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
sys.path.insert(0, str(HERE))

from shapely import from_wkb

import experiments.live_maximal_cover as live
from experiments.external_committed_crawler import ExternalCommittedCrawler
from experiments.flat40_oriented_crawler import Replay
from voronoi_app.batch_methods import _domain, derive_topology
from voronoi_app.batch_store import atomic_write, encode
import terrain_inputs as TI


class SessionReplay(Replay):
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


def build_crawler_and_domain(settlement):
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
    return ExternalCommittedCrawler(domain, blocks), occupied, domain, blocks


def certify_cover(polygons, domain, occupied):
    """After enumeration: independent geometric validation + global maximality certificates
    + exact coverage overlay (identical procedure to the restoration). Returns the record
    fields: regions / unresolved / nonmaximal / coverage / overlay."""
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
            certified[sha256(encode(vertices)).hexdigest()] = {"vertices": vertices, "proof": proof}
        elif any((probe := edge_attempts(polygon, a, b, checker))
                 and checker.witness(polygon, points(probe), independent=True) for a, b in edges(polygon)):
            nonmaximal += 1
        else:
            unresolved += 1
    overlay = exact_coverage(domain, [points(row) for row in certified.values()])
    return {"regions": certified, "unresolved": unresolved, "nonmaximal": nonmaximal,
            "maximum_overlap": max(map(int, overlay["area_by_count"])),
            "coverage": overlay["covered_percent"], "uncovered_area": overlay["uncovered_area"],
            "full_coverage": overlay["full_coverage"]}


def run(terrain, work_dir, max_seconds, batch_size, reporter):
    inputs, prov = TI.load_terrain(terrain)
    settlement = TI.settlement_snapshot(inputs["settlement"])
    crawler, occupied, domain, blocks = build_crawler_and_domain(settlement)
    target = live.checkpoint_path(settlement, work_dir)
    target.mkdir(parents=True, exist_ok=True)
    t_build = time.time()
    replay = SessionReplay(crawler, occupied, target, batch_size=batch_size)
    build_s = time.time() - t_build
    repl = lambda sign, result, elapsed: reporter(terrain, sign, result, elapsed)
    replay.run(1, max_seconds, repl)
    replay.run(-1, max_seconds, repl)
    polygons, progress, rejected = live.census(replay)
    done = all(p["complete"] for p in progress)
    record = {"key": target.name, "terrain": terrain, "enumeration_complete": done, "ready": False,
              "progress": progress, "distinct": len(polygons), "rejected_transitions": rejected,
              "record_ids": prov["record_ids"], "records_dir": prov["records_dir"],
              "crawler_build_s": round(build_s, 1)}
    if done:
        cert = certify_cover(polygons, domain, occupied)
        record.update(cert)
        record["ready"] = cert["full_coverage"] and not cert["unresolved"]
    atomic_write(target / "cover.json", encode(record))
    return {"terrain": terrain, "key": target.name, "enumeration_complete": done,
            "distinct": len(polygons), "rejected_transitions": rejected,
            "ready": record["ready"], "n_regions": len(record.get("regions", {})),
            "unresolved": record.get("unresolved"), "nonmaximal": record.get("nonmaximal"),
            "coverage": record.get("coverage"), "maximum_overlap": record.get("maximum_overlap"),
            "uncovered_area": record.get("uncovered_area"), "records_dir": prov["records_dir"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("terrain")
    ap.add_argument("--seconds", type=float, default=600)
    ap.add_argument("--batch", type=int, default=200)
    ap.add_argument("--work", default=None)
    args = ap.parse_args()
    out = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1" / args.terrain
    work = Path(args.work) if args.work else out / "work" / "cover"

    def reporter(t, sign, result, elapsed):
        line = (f"[{time.strftime('%H:%M:%S')}] {t} sign={sign} origin={result['origin']}/{result['total_origins']} "
                f"popped={result['popped']} complete={result['complete']} rssMiB="
                f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024}")
        print(line, flush=True)
        with open(out / "run.log", "a") as f:
            f.write(line + "\n")

    res = run(args.terrain, work, args.seconds, args.batch, reporter)
    (out / "cover-summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
