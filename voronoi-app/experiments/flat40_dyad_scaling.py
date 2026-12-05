"""Matched, restartable timing of the corrected Flat 40 density experiment."""
import argparse
from collections import Counter
from contextlib import contextmanager
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import platform
from resource import RUSAGE_SELF, getrusage
import sys
from time import perf_counter
from unittest.mock import patch

from shapely import from_wkb

from experiments import facewise_rerun
from experiments.external_committed_crawler import ExternalCommittedCrawler
from experiments.flat40_complete_directed_convex import frame, run
from experiments.flat40_convex_enlargement import Checker
from experiments.flat40_directed_boundary import exact_coverage
from experiments.flat40_enlarged_cover import blocked_facets
from experiments.flat40_exhaustive_resume import exact_caches
from experiments.flat40_maximal_convex_axial import exact_incidence, save, variant
from experiments.flat40_oriented_crawler import Replay
from experiments.flat40_configuration_atlas import configuration
from experiments.near_collinear_consolidation import verified_study
from experiments.occupied_vertex_pruning import read
from experiments import cross_terrain_axial as methods
from experiments.flat40_region257_inspection import packed
from voronoi_app.batch_methods import _domain, derive_topology, generate_facewise_settlement
from voronoi_app.batch_store import encode
from voronoi_app.research_data import data_root, sha256_file


class Timing:
    def __init__(self):
        self.rows = {}

    @contextmanager
    def stage(self, stage):
        start = perf_counter()
        try:
            yield
        finally:
            self.rows[stage] = {"seconds":perf_counter()-start,
                                "process_peak_rss_native":getrusage(RUSAGE_SELF).ru_maxrss}


def settlement(config, timer):
    # Time the implementation's existing call boundaries, leaving arguments
    # and returned objects unchanged.
    from contextlib import ExitStack
    from voronoi_app.registry import get_registry
    registry = get_registry()
    grid_cls = type(registry.get_grid(config["grid_generator"],config["grid_params"]))
    agg_cls = type(registry.get_aggregation(config["aggregation_strategy"],config["aggregation_params"]))
    terrain_name = registry.get_terrain
    grid_fn, agg_fn = grid_cls.generate, agg_cls.aggregate

    def grid(self, *args, **kwargs):
        with timer.stage("terrain_and_voronoi_grid"):
            return grid_fn(self,*args,**kwargs)

    def agg(self,*args,**kwargs):
        with timer.stage("dyad_aggregation"):
            return agg_fn(self,*args,**kwargs)

    with ExitStack() as stack:
        stack.enter_context(patch.object(grid_cls,"generate",grid))
        stack.enter_context(patch.object(agg_cls,"aggregate",agg))
        with timer.stage("settlement_total"):
            result = generate_facewise_settlement({},config).output
    return result


def journal_analysis(replay):
    import gzip
    polygons = set()
    rejected = Counter()
    choices = 0
    for side in ("right","left"):
        for path in sorted((replay.out/side).glob("*/*.json.gz")):
            with gzip.open(path,"rt") as stream:
                journal = json.load(stream)
            for row in journal["records"]:
                rejected.update(row["rejections"])
                choices += sum(reason in configuration_statuses() for _,reason in row["outgoing"])
                for closed in row["closed"]:
                    polygons.add(tuple(tuple(map(Fraction,p)) for p in closed["vertices"]))
    return polygons,rejected,choices


def configuration_statuses():
    from experiments.oriented_extension_turns import ADMISSIBLE
    return ADMISSIBLE


def run_size(out, archived, count, budget, config, tag):
    timer = Timing()
    total = perf_counter()
    path = out / str(count)
    path.mkdir(exist_ok=True)
    config = config | {"aggregation_params":config["aggregation_params"]|{"max_dyads":count}}
    generated = settlement(config,timer)
    with timer.stage("verify_facewise_placements"):
        placement = facewise_rerun.certify(generated)
    if not placement["valid"] or placement["completed_dyads"]!=count:
        raise ValueError(f"Invalid {count}-dyad settlement: {placement['errors']}")
    snapshot = {k:generated[k] for k in ("polygons_wkb","building_labels","dyad_open_cells","doors")}
    if count==100 and any(snapshot[k]!=archived.inputs["settlement"][k] for k in snapshot):
        raise ValueError("The freshly generated 100-dyad geometry differs from the frozen reference.")
    save(path,"settlement",generated)
    save(path,"placement-certificate",placement)
    with timer.stage("accessible_space_geometry"):
        inputs = {"settlement":generated}
        inputs["topology"] = derive_topology(inputs,{}).output
        _,occupied,domain,_ = _domain(inputs)
        blocks = [(name,p) for name,wkb in sorted(inputs["topology"]["blocks_wkb"].items())
                  for shape in [from_wkb(wkb)] for p in getattr(shape,"geoms",[shape])]
    save(path,"topology",inputs["topology"])
    if domain.geom_type!="Polygon":
        raise ValueError(f"Adapter requires one accessible Polygon, got {domain.geom_type}.")
    with timer.stage("physical_faces_and_extension_network"):
        crawler = ExternalCommittedCrawler(domain,blocks,external_boundary=frame)
        replay = Replay(crawler,occupied,path)
        schedule = {side:[t for hand,t in crawler.starts() if hand==sign]
                    for sign,side in ((1,"right"),(-1,"left"))}
    fingerprint = {"source_sha256":sha256_file(__file__),"configuration":config,
                   "snapshot_sha256":sha256(encode(snapshot)).hexdigest(),
                   "edges":[[i,packed((a,b))] for i,a,b in replay.states],
                   "starts":{side:[replay.ids[s] for s in ss] for side,ss in schedule.items()}}
    key = sha256(encode(fingerprint)).hexdigest()
    identity = path/"checkpoint-identity.json"
    if identity.exists() and read(identity)["key"]!=key:
        raise ValueError("Incompatible saved network, settlement or benchmark source.")
    save(path,"checkpoint-identity",fingerprint|{"key":key})
    before = read(path/"progress.json") if (path/"progress.json").exists() else {}
    with timer.stage("directed_enumeration_and_journals"), exact_caches():
        run(replay,schedule,budget)
    progress = read(path/"progress.json")
    complete = not any(row["pending_stack_entries"] for row in progress.values())
    with timer.stage("exact_polygon_certification_and_overlay"):
        polygons,rejections,options = journal_analysis(replay)
        checker = Checker(domain,occupied)
        certified = {}
        unresolved = 0
        for polygon in sorted(polygons):
            if not checker.witness([],polygon,independent=True):
                raise ValueError("Closed polygon failed independent exact geometry.")
            if proof := blocked_facets(checker,polygon):
                vertices = packed(polygon)
                certified[sha256(encode(vertices)).hexdigest()] = {"vertices":vertices,"proof":proof}
            else:
                unresolved += 1
        coverage = exact_coverage(domain,[[tuple(map(Fraction,p)) for p in row["vertices"]]
                                          for row in certified.values()])
    save(path,"certified-polygons",certified)
    save(path,"coverage",coverage)
    numbers = {"requested_dyads":count,"achieved_dyads":len(snapshot["building_labels"]),
               "study_extent":generated["grid"]["extent"],"dyads_per_square_unit":count/10000,
               "grid_cells":len(snapshot["polygons_wkb"]),"accessible_area":coverage["domain_area"],
               "building_faces":sum(bool(f.blocks) for f in crawler.faces),"all_physical_faces":len(crawler.faces),
               "extensions":len(crawler.tracks)-len(crawler.faces),"directed_subedges":len(replay.states),
               "progress":progress,"new_prefixes":sum(r["prefixes"]-before.get(h,{}).get("prefixes",0)
                                                     for h,r in progress.items()),
               "distinct_closed_polygons":len(polygons),"certified_maximal":len(certified),
               "unresolved":unresolved,"coverage_percent":coverage["covered_percent"],
               "enumeration_complete":complete,"ready_for_selection":complete and not unresolved and coverage["full_coverage"],
               "proposed_transitions":options+sum(rejections.values()),"rejections":dict(rejections)}
    save(path,f"measurement-{tag}",numbers|{"phases":timer.rows,"total_seconds":perf_counter()-total,
             "machine":platform.platform(),"processor":platform.machine(),"workers":1,
             "cache":"exact_caches with unchanged DFS decisions","budget_per_origin":budget})
    print(count,{k:numbers[k] for k in ("new_prefixes","certified_maximal","coverage_percent",
                                         "enumeration_complete")},flush=True)


def main():
    sys.set_int_max_str_digits(0)
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","output"): parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--prefixes-per-origin",type=int,required=True)
    parser.add_argument("--tag",required=True)
    parser.add_argument("--sizes",nargs="+",type=int,choices=(100,200),default=[100,200])
    args=parser.parse_args()
    if args.prefixes_per_origin<1:
        parser.error("Budget must be positive.")
    if any((args.output/str(n)/f"measurement-{args.tag}.json").exists() for n in args.sizes):
        parser.error("Use a fresh measurement tag.")
    archived,_,_,provenance=verified_study(args.manifest)
    config=archived.inputs["settlement"]["configuration"]
    args.output.mkdir(parents=True,exist_ok=True)
    if not (args.output/"reference-provenance.json").exists():
        save(args.output,"reference-provenance",provenance)
    for n in args.sizes:
        run_size(args.output,archived,n,args.prefixes_per_origin,config,args.tag)


if __name__=="__main__":
    main()
