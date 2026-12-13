"""Build the permanent reference manifest and the frozen-reference register for the
six-terrain seed-40 canonical study. Read-only: computes SHA-256 of existing saved files and
extracts already-certified identifiers; never regenerates geometry or reruns selection."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
VALIDATOR = "canonical-f1f5-certifier-1.0.0"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rel(p):
    return str(Path(p).relative_to(ROOT))


def head_sha():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()


def ref_files_cover(terrain_dir):
    """Return (cover_rel_path, keys_in_order)."""
    covers = list((terrain_dir / "work" / "cover").glob("*/cover.json"))
    if not covers:
        return None, None
    return rel(covers[0]), None


def terrain_entry(terrain):
    out = BASE / terrain
    s = json.loads((out / "selection-results.json").read_text())
    t = json.loads((out / "topological-results.json").read_text())
    cert_c = s["certificate"]
    cert_o = t["optimised"]["certificate"]
    cover_rel, _ = ref_files_cover(out)
    cover_path = Path(ROOT, cover_rel) if cover_rel else None
    cover = json.loads(cover_path.read_text()) if cover_path else {}
    entry = {
        "terrain": terrain, "seed": 40,
        "frozen_settlement_fingerprint": s["fps"]["settlement_fp"],
        "exact_maximal_convex_region_count": s["problem"]["regions"],
        "exact_maximal_region_dataset": {
            "path": cover_rel, "sha256": sha(cover_path) if cover_path else "unavailable",
            "coverage_percent": cover.get("coverage"),
            "unresolved": cover.get("unresolved"), "nonmaximal": cover.get("nonmaximal"),
        },
        "maximality_certificate": {
            "path": rel(out / "maximality-certificate.json"),
            "sha256": sha(out / "maximality-certificate.json"),
        },
        "candidate_pool": {
            "count": s["problem"]["candidates"],
            "fingerprint": s["fps"]["candidate_fp"],
        },
        "doorway_set_fingerprint": cert_c["fingerprints"]["doorway_set"],
        "required_winding_rank": s["problem"]["required_rank"],
        "exact_convex_region_set_fingerprint": cert_c["fingerprints"]["exact_convex_region_set"],
        "compact_map": {
            "selected_line_count": s["cardinality"],
            "selected_candidate_ids": s["selection"],
            "certificate_path": rel(out / "selection-results.json"),
            "certificate_sha256": sha(out / "selection-results.json"),
            "verdicts": cert_c["verdicts"], "feasible": cert_c["feasible"],
            "measured_winding_rank": cert_c["measured_winding_rank"],
            "deletion_minimal": s.get("deletion_minimal"),
        },
        "topologically_optimised_map": {
            "selected_line_count": t["optimised"]["cardinality"],
            "selected_candidate_ids": t["optimised"]["selection"],
            "certificate_path": rel(out / "topological-results.json"),
            "certificate_sha256": sha(out / "topological-results.json"),
            "verdicts": cert_o["verdicts"], "feasible": cert_o["feasible"],
            "measured_winding_rank": cert_o["measured_winding_rank"],
        },
        "topological_mean_depth": {
            "initial": t["start"]["topology"]["md_doorway"],
            "optimised": t["optimised"]["topology"]["md_doorway"],
            "improvement_pct": t.get("md_doorway_improvement_pct"),
            "internal_initial": t["start"]["topology"]["md_internal"],
            "internal_optimised": t["optimised"]["topology"]["md_internal"],
        },
        "optimisation_status": "best-found; deletion-minimal; locally exchange-minimal (bounded)",
        "validator": {"name": "certifier.evaluate", "version": VALIDATOR},
        "replay_verification": {
            "path": rel(out / "replay-verification.json"),
            "sha256": sha(out / "replay-verification.json"),
        },
        "figures_dir": rel(out / "figures"),
    }
    return entry


def flat_entry():
    f = json.loads((REST / "flat40-regression.json").read_text())
    c = f["certificate_28"]
    return {
        "terrain": "flat-40", "seed": 40,
        "frozen_settlement_fingerprint": f["fingerprints"]["settlement_geometry"],
        "exact_maximal_convex_region_count": f["problem"]["regions"],
        "exact_maximal_region_dataset": {
            "path": rel(Path(ROOT, "research/flat40/maximal-regions.json")),
            "sha256": sha(Path(ROOT, "research/flat40/maximal-regions.json")),
            "proved_global": True,
        },
        "maximality_certificate": {"path": "embedded in research/flat40/maximal-regions.json",
                                   "sha256": "unavailable"},
        "candidate_pool": {"count": f["problem"]["candidates"],
                           "fingerprint": f["fingerprints"]["candidate_pool"]},
        "doorway_set_fingerprint": c["fingerprints"]["doorway_set"],
        "required_winding_rank": f["problem"]["required_rank"],
        "exact_convex_region_set_fingerprint": c["fingerprints"]["exact_convex_region_set"],
        "compact_map": {
            "selected_line_count": len(f["references"]["recovered_28_ids"]),
            "selected_candidate_ids": f["references"]["recovered_28_ids"],
            "certificate_path": rel(REST / "flat40-regression.json"),
            "certificate_sha256": sha(REST / "flat40-regression.json"),
            "verdicts": c["verdicts"], "feasible": c["feasible"],
            "measured_winding_rank": c["measured_winding_rank"],
            "deletion_minimal": "unavailable",
        },
        "topologically_optimised_map": {
            "selected_line_count": "unavailable (reference 28-line map is the compact reference)",
            "selected_candidate_ids": "unavailable",
            "certificate_path": "unavailable", "certificate_sha256": "unavailable",
            "verdicts": "unavailable", "feasible": "unavailable", "measured_winding_rank": "unavailable",
        },
        "topological_mean_depth": {
            "initial": "unavailable", "optimised": "unavailable", "improvement_pct": "unavailable",
            "internal_initial": "unavailable", "internal_optimised": "unavailable",
        },
        "optimisation_status": "certified feasible reference (19<=N*<=28); topological depth not recorded as canonical reference",
        "validator": {"name": "certifier.evaluate", "version": VALIDATOR},
        "replay_verification": {"path": "covered by canonical-axial-restoration-1/tests",
                                "sha256": "unavailable"},
        "figures_dir": "diagnostics/strict-generalisation/canonical-axial-restoration-1/figures",
        "cardinality_status": "certified feasible; 19 <= N* <= 28",
    }


def hill_entry():
    s = json.loads((REST / "hill40-selection-results.json").read_text())
    t = json.loads((REST / "hill40-topological-results.json").read_text())
    covers = list((REST / "work" / "hill40-cover").glob("*/cover.json"))
    cover_path = covers[0] if covers else None
    c = s["certificate"]
    return {
        "terrain": "hill-40", "seed": 40,
        "frozen_settlement_fingerprint": s["fps"]["settlement_fp"],
        "exact_maximal_convex_region_count": s["problem"]["regions"],
        "exact_maximal_region_dataset": {
            "path": rel(cover_path) if cover_path else "unavailable",
            "sha256": sha(cover_path) if cover_path else "unavailable",
            "proved_global": True,
        },
        "maximality_certificate": {
            "path": rel(REST / "hill40-maximality-certificate.json"),
            "sha256": sha(REST / "hill40-maximality-certificate.json"),
        },
        "candidate_pool": {"count": s["problem"]["candidates"], "fingerprint": s["fps"]["candidate_fp"]},
        "doorway_set_fingerprint": c["fingerprints"]["doorway_set"],
        "required_winding_rank": s["problem"]["required_rank"],
        "exact_convex_region_set_fingerprint": c["fingerprints"]["exact_convex_region_set"],
        "compact_map": {
            "selected_line_count": s["cardinality"], "selected_candidate_ids": s["selection"],
            "certificate_path": rel(REST / "hill40-selection-results.json"),
            "certificate_sha256": sha(REST / "hill40-selection-results.json"),
            "verdicts": c["verdicts"], "feasible": c["feasible"],
            "measured_winding_rank": c["measured_winding_rank"],
            "deletion_minimal": s.get("deletion_minimal", "unavailable"),
        },
        "topologically_optimised_map": {
            "selected_line_count": t["optimised"]["cardinality"],
            "selected_candidate_ids": t["optimised"]["selection"],
            "certificate_path": rel(REST / "hill40-topological-results.json"),
            "certificate_sha256": sha(REST / "hill40-topological-results.json"),
            "verdicts": t["optimised"]["certificate"]["verdicts"],
            "feasible": t["optimised"]["certificate"]["feasible"],
            "measured_winding_rank": t["optimised"]["certificate"]["measured_winding_rank"],
        },
        "topological_mean_depth": {
            "initial": t["start"]["topology"]["md_doorway"],
            "optimised": t["optimised"]["topology"]["md_doorway"],
            "improvement_pct": t.get("md_doorway_improvement_pct"),
            "internal_initial": t["start"]["topology"]["md_internal"],
            "internal_optimised": t["optimised"]["topology"]["md_internal"],
        },
        "optimisation_status": "best-found; deletion-minimal",
        "validator": {"name": "certifier.evaluate", "version": VALIDATOR},
        "replay_verification": {"path": "covered by canonical-axial-restoration-1/tests",
                                "sha256": "unavailable"},
        "figures_dir": "diagnostics/strict-generalisation/canonical-axial-restoration-1/figures",
        "cardinality_status": "best-found; deletion-minimal",
    }


def main():
    commit = head_sha()
    terrains = {}
    terrains["flat-40"] = flat_entry()
    terrains["hill-40"] = hill_entry()
    for t in ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]:
        terrains[t] = terrain_entry(t)

    manifest = {
        "manifest": "canonical-seed40-reference-manifest",
        "version": "1.0.0",
        "created": "2026-12-13",
        "source_commit": commit,
        "repository": {"url": "https://github.com/alanpenn/aggregation",
                       "branch": "shortest-path-tangent-backbone"},
        "seed": 40,
        "stages": {
            "A_canonical_geometric_construction": "exact proved_global maximal convex spaces, admissible maximal axial candidates, complete F1-F5 constraints",
            "B_canonical_topological_optimisation": "best-found compact line selection then same-cardinality global topological mean-depth minimisation",
            "C_subsequent_angular_enrichment": "separate downstream research; NOT part of the frozen canonical minimum-line map",
        },
        "validator": {"name": "certifier.evaluate", "version": VALIDATOR},
        "terrains": terrains,
    }
    (BASE / "canonical-seed40-reference-manifest.json").write_text(json.dumps(manifest, indent=1))

    # freeze register
    register = {
        "register": "canonical-seed40-frozen-references",
        "version": "1.0.0",
        "created": "2026-12-13",
        "source_commit": commit,
        "frozen_at_commit": commit,
        "policy": ("Immutable by convention. Later experiments MUST compare their inputs and algorithms "
                   "against canonical-seed40-reference-manifest.json. Any change to the exact maximal-region "
                   "generator, candidate pool, F1-F5 predicates or selector must create a NEW versioned reference; "
                   "these frozen identities must not be silently overwritten. Compact maps are best-found, NOT "
                   "generally certified global minima (Flat retains 19 <= N* <= 28; other terrains have no proven "
                   "global lower bound). Angular-enriched selections are NOT part of these canonical sets."),
        "references": {},
    }
    for t, e in terrains.items():
        register["references"][t] = {
            "canonical_compact_map_ids": e["compact_map"]["selected_candidate_ids"],
            "canonical_compact_line_count": e["compact_map"]["selected_line_count"],
            "canonical_optimised_map_ids": e["topologically_optimised_map"]["selected_candidate_ids"],
            "canonical_optimised_line_count": e["topologically_optimised_map"]["selected_line_count"],
            "cardinality_status": e.get("cardinality_status", e["optimisation_status"]),
            "compact_map_certificate_sha256": e["compact_map"]["certificate_sha256"],
            "optimised_map_certificate_sha256": e["topologically_optimised_map"]["certificate_sha256"],
        }
    (BASE / "canonical-seed40-frozen-references.json").write_text(json.dumps(register, indent=1))
    print("wrote canonical-seed40-reference-manifest.json and canonical-seed40-frozen-references.json")
    for t, e in terrains.items():
        print(f"  {t:24s} lines={e['compact_map']['selected_line_count']} md_opt={e['topological_mean_depth']['optimised']}")


if __name__ == "__main__":
    main()
