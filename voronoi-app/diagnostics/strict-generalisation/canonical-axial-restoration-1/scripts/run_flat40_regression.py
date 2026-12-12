"""Checkpoint 1 -- Flat 40 exact-596 / 28-line regression + full F1-F5 certificate.

Reproduces the authoritative reference from saved inputs, verifies the frozen candidate
pool and exact region set, and issues a fresh per-constraint certificate WITHOUT touching
the historical certificate. Read-only w.r.t. frozen data.
"""
import json
import os
import sys
import time
from hashlib import sha256
from fractions import Fraction

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"))

import canonical_core_restored as core
import certifier

OUT = "diagnostics/strict-generalisation/canonical-axial-restoration-1"
REF28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991, 1064,
         1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]
HIST_CERT = ("diagnostics/strict-generalisation/axial-28-solution-landscape-1/inventory.json")


def main():
    t0 = time.time()
    log = []
    P = core.canonical_flat40_problem()
    log.append(f"problem regions={len(P.regions)} candidates={len(P.lines)} "
               f"doors={len(P.doors)} required_rank={P.required} missing_regions={len(P.missing)}")

    cand_fp = core.candidate_pool_fingerprint(P)
    settlement_fp = core.settlement_fingerprint(P)
    region_fp = core.region_set_fingerprint(P)

    historical = json.load(open(HIST_CERT))
    hist_ids = sorted(int(i) for i in historical["maps"]["28"])
    log.append(f"historical pool sha={historical['candidate_pool_sha256'][:16]}  "
               f"computed={cand_fp[:16]}  match={cand_fp == historical['candidate_pool_sha256']}")
    log.append(f"historical region_count={historical['region_count_596']} computed={len(P.regions)}")

    cert28 = certifier.evaluate(P, REF28, settlement_fp=settlement_fp, candidate_fp=cand_fp)
    log.append(f"REF28 == historical 28 ids: {REF28 == hist_ids}")
    log.append(f"REF28 certificate: feasible={cert28['feasible']} verdicts={cert28['verdicts']} "
               f"rank={cert28['measured_winding_rank']}/{cert28['required_winding_rank']} "
               f"regions={cert28['regions_covered']}/{cert28['regions_total']} "
               f"doors={cert28['doorways_served']}/{cert28['doorways_total']}")

    # selected IDs identify correct exact geometry (round-trip through pool)
    geom_ok = all(P.lines[i].line_id == i for i in REF28)
    # coverage-only greedy (25) must fail F4 (illustrative, reused predicate)
    greedy25 = core.coverage_only_greedy(P)
    cert_greedy = certifier.evaluate(P, greedy25, settlement_fp=settlement_fp, candidate_fp=cand_fp)
    log.append(f"coverage-only greedy {len(greedy25)} lines feasible={cert_greedy['feasible']} "
               f"verdicts={cert_greedy['verdicts']}")

    # legacy certify (F1,F3,F4,F5 only) agrees on 28 for the passed constraints
    legacy_ok, legacy_why = core.legacy_certify(P, REF28)

    record = {
        "terrain": "Flat", "seed": 40,
        "problem": {"regions": len(P.regions), "candidates": len(P.lines),
                    "doors": len(P.doors), "required_rank": P.required,
                    "missing_regions": len(P.missing)},
        "fingerprints": {"settlement_geometry": settlement_fp, "candidate_pool": cand_fp,
                         "exact_convex_region_set": region_fp},
        "references": {
            "historical_28_ids": hist_ids,
            "recovered_28_ids": REF28,
            "ids_match": REF28 == hist_ids,
            "pool_sha_match": cand_fp == historical["candidate_pool_sha256"],
            "region_count_match": len(P.regions) == historical["region_count_596"],
            "selected_geometry_roundtrip": geom_ok,
        },
        "certificate_28": cert28,
        "coverage_only_greedy": {"ids": sorted(greedy25), "certificate": cert_greedy},
        "legacy_certify": {"feasible": legacy_ok, "reason": legacy_why,
                           "note": "legacy F1,F3,F4,F5 only -- omits F2"},
        "seconds": round(time.time() - t0, 1),
    }
    with open(f"{OUT}/flat40-regression.json", "w") as f:
        json.dump(record, f, indent=1)

    with open(f"{OUT}/run.log", "a") as f:
        for line in log:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] flat40: {line}\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
