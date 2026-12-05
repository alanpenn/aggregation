"""Time downstream archived Flat 40 stages from its verified complete convex cover."""
import argparse
from pathlib import Path
import sys
from time import perf_counter

from experiments import cross_terrain_axial as methods
from experiments.flat40_dyad_scaling import Timing
from experiments.flat40_maximal_convex_axial import exact_incidence, save, variant
from experiments.flat40_region257_inspection import packed
from experiments.near_collinear_consolidation import certificate, verified_study
from experiments.occupied_vertex_pruning import read
from voronoi_app.batch_methods import _domain
from voronoi_app.exact_enumeration import generate_fresh_exact_candidate_pool
from voronoi_app.research_data import sha256_file
from fractions import Fraction


def replay(manifest,out):
    timer=Timing()
    with timer.stage("verify_frozen_inputs"):
        archived,_,_,provenance=verified_study(manifest)
    project=Path(__file__).resolve().parents[1]
    root=project/"diagnostics"/"strict-generalisation"
    cover=read(project/"research"/"flat40"/"maximal-regions.json")["regions"]
    polygons={k:[tuple(map(Fraction,p)) for p in v["vertices"]] for k,v in cover.items()}
    base=root/"flat40-maximal-convex-axial-selection-1"
    expected=read(base/"comparison.json")["maps"]["B-C-H"]
    opened,occupied,_,_=_domain(archived.inputs)
    with timer.stage("maximal_axial_candidate_generation"):
        problem,audit=generate_fresh_exact_candidate_pool(opened,occupied)
        lines=problem.pool.candidates
    with timer.stage("maximal_axial_candidate_clearance"):
        if [(l.line_id,l.start,l.end) for l in lines] != [(l.line_id,l.start,l.end) for l in archived.lines]:
            raise ValueError("The timed candidate pool differs from the archived geometry.")
        if not all(archived.clear(l.line_id) for l in lines):
            raise ValueError("Fresh candidate clearance failed.")
    with timer.stage("candidate_to_maximal_region_incidence"):
        matrix=exact_incidence(lines,polygons)
        if matrix["by_region"]!=read(base/"incidence-B.json")["by_region"]:
            raise ValueError("The timed incidence differs from the archived matrix.")
        study=variant(archived,matrix)
    with timer.stage("complementary_tangent_initial_selection"):
        raw,anchors,vertices,_=methods.preselect(study)
    selected=set(raw)
    with timer.stage("structural_completion_and_repair"):
        repairs,error=methods.repair(study,selected)
        if error:
            raise ValueError(error)
        study.confirmed(frozenset(selected))
    with timer.stage("sheaf_catalogue"):
        groups=methods.catalog(study,selected,anchors)
    study.counts.clear()
    deletions=[]
    with timer.stage("unrestricted_ch_deletion"):
        blockers=study.reduce(selected,"sheaf",deletions)
    direct=sorted(selected)
    with timer.stage("bounded_exchanges"):
        exchanges=study.exchange(selected,"sheaf")
    with timer.stage("final_independent_structural_certification"):
        cert=certificate(study,selected)
        if cert!=expected["certificate"]:
            raise ValueError("The timed C-H result differs from the archived certificate.")
    save(out,"100-downstream-reference",{"phases":timer.rows,"candidate_count":len(lines),
         "candidate_audit":audit.counts,"region_count":len(polygons),
         "incidences":sum(map(len,matrix["by_region"].values())),"initial_count":len(raw),
         "vertices":len(vertices),"repairs":repairs,"sheaf_count":len(groups),"deletions":deletions,
         "direct_ids":direct,"exchanges":exchanges,"blockers":blockers,"validator_calls":dict(study.counts),
         "certified":cert,"source":provenance,"module_sha256":sha256_file(__file__)})
    print("Fresh 100-dyad downstream timings and saved 31-line certificate verified.",flush=True)


if __name__=="__main__":
    sys.set_int_max_str_digits(0)
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    if (a.output/"100-downstream-reference.json").exists():
        p.error("The reference measurement already exists.")
    replay(a.manifest,a.output)
