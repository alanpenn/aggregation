"""Checkpoint 2 (final) + Checkpoint 3 -- load the generated exact Hill 40 cover,
build the canonical F1-F5 problem, run stage A (min feasible cardinality) and stage B
(fixed-cardinality topological mean-depth optimisation). Angular metrics not used.

Inputs: the generated exact cover (work/hill40-cover/<key>/cover.json) + the FROZEN Hill 40
settlement/topology/candidates. Nothing frozen is regenerated.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"))

import networkx as nx

import canonical_core_restored as core
import certifier
import topological_eval as TE
import verify_exact_cover as V

OUT = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
DATA = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"
FACE = DATA / "strict-generalisation/facewise-1"
XT = DATA / "strict-generalisation/cross-terrain-constructive-1"


def hill_inputs():
    refs = {k: v["record"] for k, v in json.loads((XT / "inputs.json").read_text())["hill-40"]["records"].items()}
    settlement = json.loads((FACE / "records" / refs["settlement"] / "output.json").read_text())
    topology = json.loads((FACE / "records" / refs["topology"] / "output.json").read_text())
    candidates = json.loads((FACE / "records" / refs["candidates"] / "output.json").read_text())
    return {"settlement": settlement, "topology": topology, "candidates": candidates}, refs


def find_cover():
    covers = list((OUT / "work").glob("hill40-cover/*/cover.json"))
    covers = [c for c in covers if json.loads(c.read_text()).get("enumeration_complete")]
    if not covers:
        raise SystemExit("no complete exact Hill 40 cover found yet")
    return covers[0]


def stage_a(P, fps, log):
    """Minimum feasible cardinality: greedy coverage seed -> rank repair -> connect ->
    deletion under exact F1-F5 -> bounded two-for-one -> repeat deletion."""
    t0 = time.time()
    rel29 = [i for i, l in enumerate(P.lines)]  # placeholder
    # coverage-first greedy with full feasibility awareness
    sel = set()
    covered = set()
    served = set()
    targets = set(P.regions)
    while covered != targets or len(served) < len(P.doors):
        cand = [i for i in range(len(P.lines)) if i not in sel]
        if not cand:
            break
        best = max(cand, key=lambda i: (len(P.cand_regions[i] - covered),
                                        len(P.cand_doors[i] - served),
                                        float(P.lines[i].length), -i))
        if not (P.cand_regions[best] - covered or P.cand_doors[best] - served):
            break
        sel.add(best); covered |= P.cand_regions[best]; served |= P.cand_doors[best]
    log(f"greedy seed lines={len(sel)} covered={len(covered)}/{len(targets)} served={len(served)}/{len(P.doors)}")
    # rank repair
    from voronoi_app.exact_axial import _segment_graph
    sel = _rank_repair(P, sel, log)
    sel = _connect(P, sel, log)
    log(f"after repair+connect lines={len(sel)} verdict={certifier.evaluate(P, sel, **fps)['verdicts']}")
    sel = _delete(P, sel, fps, log)
    sel = _two_for_one(P, sel, fps, log)
    sel = _delete(P, sel, fps, log)
    cert = certifier.evaluate(P, sel, **fps)
    log(f"stage A final lines={len(sel)} feasible={cert['feasible']} ({round(time.time()-t0,1)}s)")
    return sorted(sel), cert


def _rank_repair(P, sel, log):
    sel = set(sel)
    r = P.rank(sel)
    cands = [i for i in range(len(P.lines)) if i not in sel]
    while r < P.required and cands:
        best = None; bestr = r
        for c in cands:
            rr = P.rank(sel | {c})
            if rr > bestr:
                bestr = rr; best = c
            if rr >= P.required:
                best = c; break
        if best is None:
            break
        sel.add(best); cands.remove(best); r = P.rank(sel)
    return sel


def _connect(P, sel, log):
    from voronoi_app.exact_axial import _segment_graph
    sel = set(sel)
    while sel and nx.number_connected_components(_segment_graph([P.lines[i] for i in sorted(sel)])) != 1:
        cur = nx.number_connected_components(_segment_graph([P.lines[i] for i in sorted(sel)]))
        best = None
        for c in range(len(P.lines)):
            if c in sel:
                continue
            n = nx.number_connected_components(_segment_graph([P.lines[i] for i in sorted(sel | {c})]))
            if best is None or n < best[0]:
                best = (n, c)
            if n == 1:
                break
        if best is None or best[0] >= cur:
            break
        sel.add(best[1])
    return sel


def _feasible(P, sel, fps):
    return certifier.evaluate(P, sel, **fps)["feasible"]


def _delete(P, sel, fps, log):
    changed = True
    while changed:
        changed = False
        for i in sorted(sel):
            trial = sel - {i}
            if trial and _feasible(P, trial, fps):
                sel = trial; changed = True; break
    log(f"after deletion lines={len(sel)}")
    return sel


def _two_for_one(P, sel, fps, log, budget=60000):
    sel = set(sel); tested = 0; improved = True
    while improved and tested < budget:
        improved = False
        sl = sorted(sel); cands = [i for i in range(len(P.lines)) if i not in sel]
        for a in sl:
            for b in sl:
                if b <= a:
                    continue
                keep = sel - {a, b}
                for c in cands:
                    tested += 1
                    if tested >= budget:
                        break
                    if P.rank(keep | {c}) != P.required:
                        continue
                    if _feasible(P, keep | {c}, fps):
                        sel = keep | {c}; improved = True; break
                if improved or tested >= budget:
                    break
            if improved or tested >= budget:
                break
    log(f"two-for-one tested={tested} lines={len(sel)}")
    return sel


def stage_b(P, sel, fps, log, budget=200000):
    """Fixed-cardinality 1-for-1 exchanges minimising fixed-doorway topological mean depth."""
    t0 = time.time()
    sel = set(sel)
    base = TE.evaluate(P, sel)
    cur = base["md_doorway"]
    tested = 0; improved = True; accepted = []
    while improved and tested < budget:
        improved = False
        for a in sorted(sel):
            for c in range(len(P.lines)):
                if c in sel:
                    continue
                tested += 1
                if tested >= budget:
                    break
                trial = (sel - {a}) | {c}
                if P.rank(trial) != P.required:
                    continue
                if not _feasible(P, trial, fps):
                    continue
                md = TE.evaluate(P, trial)["md_doorway"]
                if md < cur - 1e-12:
                    sel = trial; cur = md; improved = True; accepted.append({"out": a, "in": c, "md": md})
                    break
            if improved or tested >= budget:
                break
    log(f"stage B exchanges tested={tested} accepted={len(accepted)} md {base['md_doorway']:.4f} -> {cur:.4f} ({round(time.time()-t0,1)}s)")
    return sorted(sel), accepted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["geometry", "selection", "all"])
    ap.add_argument("--budget-b", type=int, default=200000)
    args = ap.parse_args()
    loglines = []

    def log(m):
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] hill: {m}"
        print(line, flush=True); loglines.append(line)
        with open(OUT / "run.log", "a") as f:
            f.write(line + "\n")

    cover_path = find_cover()
    cover = json.loads(cover_path.read_text())
    log(f"loaded exact cover {cover_path.parent.name} distinct={cover['distinct']} "
        f"regions={len(cover['regions'])} coverage={cover['coverage']} unresolved={cover['unresolved']} "
        f"nonmaximal={cover['nonmaximal']} max_overlap={cover['maximum_overlap']}")

    inputs, refs = hill_inputs()
    # domain / blocks for verification
    from voronoi_app.batch_methods import _domain
    from shapely import from_wkb
    opened, occupied, domain, occ_union = _domain(inputs)

    recs = cover["regions"]
    report = V.verify(recs, domain, occ_union, {"nonmaximal": [], "unresolved": []})
    (OUT / "hill40-maximality-certificate.json").write_text(json.dumps({
        "cover_key": cover_path.parent.name, "cover_sha256": core.sha256(cover_path.read_bytes()).hexdigest()
        if hasattr(core, "sha256") else None,
        "enumeration_complete": cover["enumeration_complete"], "distinct": cover["distinct"],
        "certified_regions": len(recs), "coverage_percent": cover["coverage"],
        "uncovered_area": cover["uncovered_area"], "maximum_overlap": cover["maximum_overlap"],
        "rejected_transitions": cover["rejected_transitions"],
        **{k: v for k, v in report.items()},
    }, indent=1))
    log(f"cover verification complete={report['complete']} nonconvex={len(report['nonconvex'])} "
        f"outside={len(report['outside_domain'])} dups={len(report['duplicates'])} "
        f"subsets={len(report['strict_subsets'])} cover_frac={report['domain_coverage_fraction']:.6f}")

    if args.stage == "geometry":
        return

    # Build canonical problem (exact regions from generated cover + frozen inputs)
    regions, rings = {}, {}
    for i, (k, row) in enumerate(recs.items()):
        ring = [tuple(V.Fraction(x) for x in p) for p in row["vertices"]]
        if ring[0] != ring[-1]:
            ring = ring + [ring[0]]
        rings[i] = ring
        from shapely.geometry import Polygon
        regions[i] = Polygon([(float(x), float(y)) for x, y in ring[:-1]])
    meta = {"region_count": len(regions), "model": core.REGION_MODEL_EXACT,
            "sha256": cover_path.parent.name}
    settlement_fp = core.sha256(json.dumps(sorted(inputs["settlement"]["polygons_wkb"].items()),
                                           default=str).encode()).hexdigest()
    P = core.CanonicalProblem("hill40", inputs, regions, meta, settlement_fp, rings=rings)
    fps = {"settlement_fp": settlement_fp, "candidate_fp": core.candidate_pool_fingerprint(P)}
    log(f"problem regions={len(P.regions)} candidates={len(P.lines)} doors={len(P.doors)} "
        f"required_rank={P.required} missing_regions={len(P.missing)} "
        f"served_by_any={len(P.visible_doors(range(len(P.lines))))}")

    selA, certA = stage_a(P, fps, log)
    resA = TE.evaluate(P, selA)
    stage_results = {"stage": "A", "selection": selA, "cardinality": len(selA),
                     "certificate": certA, "topology": resA, "fps": fps}
    (OUT / "hill40-selection-results.json").write_text(json.dumps(stage_results, indent=1))
    log(f"stage A topology md_internal={resA['md_internal']:.4f} md_doorway={resA['md_doorway']:.4f}")

    selB, accepted = stage_b(P, selA, fps, log, budget=args.budget_b)
    certB = certifier.evaluate(P, selB, **fps)
    resB = TE.evaluate(P, selB)
    (OUT / "hill40-topological-results.json").write_text(json.dumps({
        "start": {"cardinality": len(selA), "topology": resA},
        "optimised": {"selection": selB, "cardinality": len(selB), "topology": resB,
                      "certificate": certB},
        "exchanges_accepted": accepted,
        "lines_symmetric_difference": sorted(set(selA) ^ set(selB)),
    }, indent=1))
    log(f"stage B final cardinality={len(selB)} feasible={certB['feasible']} "
        f"md_doorway={resB['md_doorway']:.4f} md_internal={resB['md_internal']:.4f}")


if __name__ == "__main__":
    main()
