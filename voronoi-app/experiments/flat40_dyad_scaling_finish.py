"""Time the live C-H pipeline after the 200-dyad cover has passed its gates."""
import argparse
from contextlib import ExitStack
from functools import wraps
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

from experiments.flat40_dyad_scaling import Timing
from experiments.flat40_maximal_convex_axial import save
from experiments.occupied_vertex_pruning import read
from voronoi_app import complementary_axial as axial


def require_ready(case):
    progress = read(case/"progress.json")
    matched = [read(p) for p in case.glob("measurement-*.json")]
    if (not matched or not any(m["ready_for_selection"] and m["progress"]==progress for m in matched)
            or any(row["pending_stack_entries"] or row["completed_origins"]!=row["origin_count"]
                   for row in progress.values())
            or not read(case/"coverage.json")["full_coverage"]):
        raise ValueError("C-H requires the fully exhausted and certified maximal cover.")


def finish(case):
    require_ready(case)
    timer = Timing()
    started = perf_counter()
    polygons = read(case/"certified-polygons.json")
    snapshot = read(case/"settlement.json")

    def wrapped(module,name,label):
        actual = getattr(module,name)

        @wraps(actual)
        def call(*args,**kwargs):
            with timer.stage(label):
                return actual(*args,**kwargs)
        return patch.object(module,name,call)

    with ExitStack() as stack:
        for name,label in (("generate_fresh_exact_candidate_pool","maximal_axial_candidate_generation"),
                           ("exact_region_lines","candidate_to_maximal_region_incidence"),
                           ("preselect","complementary_tangent_initial_selection"),
                           ("repair","structural_completion_and_repair"),("catalog","sheaf_catalogue")):
            stack.enter_context(wrapped(axial,name,label))
        with timer.stage("candidate_incidence_and_clearance_total"):
            study = axial.ComplementaryStudy.from_settlement(snapshot,maximal_regions=polygons)
        with timer.stage("preparation_total"):
            prepared = study.prepare()
    if prepared.failure:
        raise ValueError(prepared.failure)
    with timer.stage("unrestricted_ch_deletion_including_validation"):
        reduced = study.reduce_prepared(prepared,"sheaf")
    if not reduced.certified:
        raise ValueError(reduced.failure)
    with timer.stage("bounded_exchanges_including_validation"):
        improved = study.improve(reduced,"sheaf")
    if not improved.certified:
        raise ValueError(improved.failure)
    with timer.stage("final_independent_structural_certification"):
        certificate = study.summary(improved.ids,independent=True)
    if not certificate["certified"]:
        raise ValueError("Final structural certification failed.")
    save(case,"downstream",{"phases":timer.rows,"total_seconds":perf_counter()-started,
         "candidates":len(study.lines),"incidences":sum(map(len,study.regions.values())),
         "final_ids":improved.ids,"certificate":certificate,"deletions":reduced.deletions,
         "exchanges":improved.exchanges,
         "dynamic_validation_calls":reduced.winding_checks+improved.winding_checks})


if __name__=="__main__":
    sys.set_int_max_str_digits(0)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",type=Path,required=True)
    a = parser.parse_args()
    if (a.case/"downstream.json").exists():
        parser.error("The downstream measurement already exists.")
    finish(a.case)
