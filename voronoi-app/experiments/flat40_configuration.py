"""Exact graph construction and reproducible configurational measures for Flat 40."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from heapq import heappop, heappush
from itertools import combinations
from math import atan2, hypot, comb
from pathlib import Path
import sys

import networkx as nx
import numpy as np
from scipy.stats import skew
from shapely.strtree import STRtree

from experiments.face_extension_cover import bounds
from experiments.flat40_maximal_convex_axial import exact_incidence, save, variant
from experiments.flat40_region257_inspection import convex_intersection, exact_area, packed
from experiments.near_collinear_consolidation import certificate, verified_study
from experiments.occupied_vertex_pruning import read
from voronoi_app.angular import _cross, _direction, _intersections
from voronoi_app.batch_routing_reference import MasterNetwork
from voronoi_app.region_incidence_angular import halfplanes
from voronoi_app.research_data import sha256_file

SCALE = 10**10
MEASURES = ("degree","depth","integration","choice")


def line_graph(lines):
    g = nx.Graph()
    g.add_nodes_from((l.line_id, {"points":packed((l.start,l.end))}) for l in lines)
    for a,b in combinations(lines,2):
        hit = _intersections(a.start,a.end,b.start,b.end)
        if hit:
            g.add_edge(a.line_id,b.line_id,points=packed(sorted(hit)))
    return g


def segments(lines):
    master = MasterNetwork(lines,[])
    coords = {i:p for p,i in master.nodes.items()}
    g = nx.Graph()
    states = nx.DiGraph()
    locations = defaultdict(list)
    for i,(a,b,length,_,owners) in enumerate(master.edges):
        g.add_node(i, points=packed((coords[a],coords[b])), length=length,
                   owners=sorted(lines[j].line_id for j in owners))
        states.add_nodes_from(((i,0),(i,1)))
        locations[a].append((i,0,b))
        locations[b].append((i,1,a))
    for junction, group in sorted(locations.items()):
        p = coords[junction]
        for (i,si,a),(j,sj,b) in combinations(group,2):
            u,v = _direction(coords[a],p),_direction(p,coords[b])
            angle = atan2(float(abs(_cross(u,v))),float(sum(x*y for x,y in zip(u,v))))
            units = round(SCALE*angle)
            g.add_edge(i,j,junction=packed((p,))[0],angle_radians=angle,angle_units=units)
            states.add_edge((i,1-si),(j,sj),units=units,junction=packed((p,))[0])
            states.add_edge((j,1-sj),(i,si),units=units,junction=packed((p,))[0])
    for line in lines:
        owned = [tuple(tuple(map(F,p)) for p in row["points"]) for _,row in g.nodes(data=True)
                 if line.line_id in row["owners"]]
        owned.sort(key=lambda segment:min(segment))
        chain = [tuple(sorted(pair)) for pair in owned]
        if (not chain or chain[0][0] != min(line.start,line.end)
                or chain[-1][1] != max(line.start,line.end)
                or any(a[1]!=b[0] for a,b in zip(chain,chain[1:]))):
            raise ValueError(f"Atomic segments do not tile candidate {line.line_id}.")
    return g, states


def polygon_graph(polys):
    g = nx.Graph()
    keys = list(polys)
    boxes = [bounds((tuple(map(min,zip(*p))),tuple(map(max,zip(*p))))) for p in polys.values()]
    index = STRtree(boxes)
    planes = {k:halfplanes(p+p[:1]) for k,p in polys.items()}
    areas = {k:exact_area(p) for k,p in polys.items()}
    totals = Counter()
    for i,k in enumerate(keys):
        p = polys[k]
        pairs = list(zip(p,p[1:]+p[:1]))
        centre = tuple(sum((a[d]+b[d])*_cross(a,b) for a,b in pairs) /
                       (3*sum(_cross(a,b) for a,b in pairs)) for d in (0,1))
        perimeter = sum(hypot(*map(float,_direction(a,b))) for a,b in pairs)
        g.add_node(k, points=packed(p), area=str(areas[k]), perimeter=perimeter,
                   centroid=packed((centre,))[0])
        for raw in sorted(index.query(boxes[i])):
            if raw <= i:
                continue
            j = keys[int(raw)]
            area = exact_area(convex_intersection(p,planes[j]))
            if area:
                if area != exact_area(convex_intersection(polys[j],planes[k])):
                    raise ValueError("Exact overlap differs by clipping direction.")
                g.add_edge(k,j,area=str(area))
                totals[k] += area
                totals[j] += area
    for k in g:
        degree = g.degree(k)
        g.nodes[k].update(neighbours=degree,total_overlap=str(totals[k]),
                          mean_overlap=str(totals[k]/degree) if degree else None,
                          mean_local_multiplicity=str(1+totals[k]/areas[k]))
    return g


def angular_paths(g, states):
    """Physical segment endpoints with free orientation and lexicographic angle/hops."""
    depths, raw = {}, Counter()
    for source in g:
        start = [(source,0),(source,1)]
        dist = dict.fromkeys(start,(0,0))
        count = Counter(dict.fromkeys(start,1))
        prev = defaultdict(list)
        queue = [(0,0,s) for s in start]
        order = []
        while queue:
            a,h,u = heappop(queue)
            if dist[u] != (a,h):
                continue
            order.append(u)
            for v,d in states[u].items():
                trial = (a+d["units"],h+1)
                if v not in dist or trial < dist[v]:
                    dist[v] = trial
                    count[v] = count[u]
                    prev[v] = [u]
                    heappush(queue,(*trial,v))
                elif trial == dist[v]:
                    count[v] += count[u]
                    prev[v].append(u)
        demand = Counter()
        distances = []
        for target in g:
            if target == source:
                continue
            options = [v for v in ((target,0),(target,1)) if v in dist]
            if not options:
                continue
            best = min(dist[v] for v in options)
            winners = [v for v in options if dist[v] == best]
            n = sum(count[v] for v in winners)
            for v in winners:
                demand[v] = count[v]/n
            distances.append(best[0]/SCALE)
        depths[source] = float(np.mean(distances)) if distances else None
        downstream = Counter()
        for v in reversed(order):
            mass = downstream[v]+demand[v]
            for u in prev[v]:
                downstream[u] += mass*count[u]/count[v]
            if v[0] != source:
                raw[v[0]] += downstream[v]/2
    return depths,raw


def describe(values):
    data = np.array([v for v in values if v is not None],dtype=float)
    if not len(data):
        return {"count":0}
    return {"count":len(data),"mean":float(np.mean(data)),"median":float(np.median(data)),
            "std_population":float(np.std(data)),"min":float(min(data)),"max":float(max(data)),
            **{f"p{k}":float(np.percentile(data,k)) for k in (5,25,75,95)},
            "skewness":float(skew(data,bias=False)) if len(data)>=3 and np.ptp(data)>0 else None}


def correlation(x,y,weights=None):
    rows = [(a,b,w) for a,b,w in zip(x,y,weights if weights is not None else [1]*len(x),strict=True)
            if a is not None and b is not None]
    n = len(rows)
    if n<2:
        return {"r":None,"n":n,"undefined":"insufficient defined pairs"}
    x,y,w = np.asarray(rows,dtype=float).T
    if np.ptp(x)==0 or np.ptp(y)==0:
        return {"r":None,"n":n,"undefined":"constant variable"}
    x,y = x-np.average(x,weights=w), y-np.average(y,weights=w)
    r = float(np.clip(np.sum(w*x*y)/np.sqrt(np.sum(w*x*x)*np.sum(w*y*y)),-1,1))
    return {"r":r,"r_squared":r*r,"n":n}


def measure(g, states=None):
    components = sorted(nx.connected_components(g),key=lambda c:(-len(c),min(c)))
    if states is None:
        depth = {s:sum(d.values())/(len(d)-1) if len(d)>1 else None
                 for s,d in nx.all_pairs_shortest_path_length(g)}
        raw = nx.betweenness_centrality(g,normalized=False,endpoints=False)
    else:
        depth,raw = angular_paths(g,states)
    records = {}
    for component in components:
        n = len(component)
        denom = (n-1)*(n-2)/2
        for i in sorted(component):
            d = depth[i]
            records[i] = {"degree":g.degree(i),"depth":d,"integration":None if d is None else 1/(1+d),
                          "choice_raw":raw[i],"choice":raw[i]/denom if denom else 0.0}
    def summary(keys):
        sub = [records[i] for i in keys]
        return {"statistics":{k:describe([r[k] for r in sub]) for k in (*MEASURES,"choice_raw")},
                "intelligibility":correlation([r["degree"] for r in sub],[r["integration"] for r in sub]),
                "zero_choice_fraction":sum(r["choice_raw"]==0 for r in sub)/len(sub),
                "top_nodes":{k:sorted((i for i in keys if records[i][k] is not None),
                                      key=lambda i:(-records[i][k],i))[:10] for k in ("integration","choice")}}
    return {"nodes":len(g),"edges":g.number_of_edges(),"components":len(components),
            "component_sizes":[len(c) for c in components],"largest_share":len(components[0])/len(g),
            "cycle_rank":g.number_of_edges()-len(g)+len(components),"per_node":records,
            "full":summary(sorted(g)),"largest":summary(sorted(components[0]))}


def convex_correlations(g, result):
    keys = sorted(g)
    area = [float(F(g.nodes[k]["area"])) for k in keys]
    columns = {"area":area,
               **{field:[float(F(g.nodes[k][field])) for k in keys]
                  for field in ("total_overlap","mean_local_multiplicity")},
               **{field:[result["per_node"][k][field] for k in keys] for field in MEASURES}}
    return {f"{a} ~ {b}":{"node_weighted":correlation(x,y),"area_weighted":correlation(x,y,area)}
            for (a,x),(b,y) in combinations(columns.items(),2)}


def export_graph(out,name,g,states=None):
    payload = {"nodes":[{"id":i,**g.nodes[i]} for i in sorted(g)],
               "edges":[{"source":i,"target":j,**d} for i,j,d in g.edges(data=True)]}
    if states is not None:
        payload["angular_states"] = sorted(states)
        payload["angular_transitions"] = [{"source":i,"target":j,**d} for i,j,d in states.edges(data=True)]
    save(out,name,payload)


def run(manifest,out):
    root = Path(__file__).resolve().parents[1]
    base = root/"diagnostics"/"strict-generalisation"
    from experiments.verify_flat40_transfer import verify_records
    verify_records()
    study,ch,_,source = verified_study(manifest)
    ref = base/"flat40-maximal-convex-axial-selection-1"
    registry_path = root/"research"/"flat40"/"maximal-regions.json"
    minimum = base/"flat40-maximal-convex-minimum-1"/"combined-results.json"
    archived = read(ref/"comparison.json")["maps"]
    matrix = read(ref/"incidence-B.json")
    registry = read(registry_path)["regions"]
    polygons = {k:[tuple(map(F,p)) for p in row["vertices"]] for k,row in registry.items()}
    recomputed = exact_incidence(study.lines,polygons)
    if recomputed["by_region"]!=matrix["by_region"]:
        raise ValueError("Strict candidate-region incidence differs.")
    maximal = variant(study,matrix)
    maps = {"34-H":(ch,study,archived["A-C-H"]["certificate"]),
            "31-H":(archived["B-C-H"]["ids"],maximal,archived["B-C-H"]["certificate"])}
    for row in read(minimum)["smaller"]:
        if len(row["ids"])==29:
            ids = row["ids"]
            label = "29-H" if 1278 in ids else "29-S"
            maps[label] = (ids,maximal,row["certificate"])
    if set(maps)!={"34-H","31-H","29-H","29-S"}:
        raise ValueError("Unexpected reference inventory.")
    out.mkdir(parents=True,exist_ok=False)
    save(out,"provenance",source|{"local_files":{str(p.relative_to(root)):sha256_file(p) for p in
           (registry_path,minimum,ref/"comparison.json",ref/"incidence-B.json")},
           "analysis_sha256":sha256_file(__file__)})
    analyses={}
    for name,(ids,case,expected) in maps.items():
        if certificate(case,set(ids))!=expected:
            raise ValueError(f"Structural certificate differs on {name}.")
        lines = [study.lines[i] for i in sorted(ids)]
        axial = line_graph(lines)
        if {frozenset(e) for e in axial.edges}!={frozenset(e) for e in study.graph.subgraph(ids).edges}:
            raise ValueError("Exact intersections differ from archived graph.")
        segment, states = segments(lines)
        al, st, sa = (f"{name}-{suffix}" for suffix in ("axial","segment","angular"))
        export_graph(out,al,axial)
        export_graph(out,st,segment,states)
        analyses[al]=measure(axial)
        analyses[st]=measure(segment)
        analyses[sa]=measure(segment,states)
        analyses[sa].update(angular_states=len(states),angular_transitions=states.number_of_edges())
        print(name,len(axial),axial.number_of_edges(),len(segment),flush=True)
    convex = polygon_graph(polygons)
    bands = read(base/"flat40-exhaustive-convex-1"/"coverage-progression.json")[-1]["area_by_count"]
    pair_area = sum(F(d["area"]) for _,_,d in convex.edges(data=True))
    overlay_area = sum(comb(int(k),2)*F(v) for k,v in bands.items())
    if pair_area != overlay_area:
        raise ValueError("Exact overlap edges disagree with the independent overlay second moment.")
    save(out,"validation",{
        "convex_pair_area_equals_exact_overlay_second_moment":True,
        "total_pair_overlap_area":str(pair_area),
        "verified_reference":{name:{"ids":ids,"certificate":cert} for name,(ids,_,cert) in maps.items()},
        "archived_overlap_distribution_sha256":sha256_file(
            base/"flat40-exhaustive-convex-1"/"coverage-progression.json")})
    save(out,"protocol",{
        "axial":"Exact closed-interval intersections, all contacts, canonical candidate IDs.",
        "segment":"Exact MasterNetwork atomic segments without doorway stops. Physical nodes adjacent at shared junctions; directed traversal orientations define turns.",
        "turn":"Deflection in radians from incoming heading to outgoing heading. Round each edge to the nearest 1e-10 radian. Lexicographic total angle then hops. Starting and ending orientation free. No immediate U-turn on the same segment.",
        "convex":"Positive exact intersection area only. Local multiplicity averaged over each polygon is one plus summed pair overlap divided by polygon area.",
        "depth":"Arithmetic mean distance to other reachable nodes, isolated nodes undefined.",
        "integration":"1 / (1 + mean depth), the project convention. No RA or RRA transformation.",
        "choice":"Unordered endpoint pairs, endpoint contributions excluded, equal complete shortest paths split demand. Angular choice sums internal visits to either orientation of each physical segment. Raw counts divided by the component's (n-1)(n-2)/2; zero for components of size two or less.",
        "intelligibility":"Pearson r between unweighted physical degree and integration, with undefined values flagged.",
        "distributions":"Population standard deviation, linear percentiles, and bias-corrected sample skewness.",
        "comparability":"Full-graph summaries include all nodes and largest-component summaries are separate. Angular and unweighted depths have different units."
    })
    export_graph(out,"convex",convex)
    analyses["convex"]=measure(convex)
    save(out,"convex-correlations",convex_correlations(convex,analyses["convex"]))
    save(out,"measures",analyses)
    from experiments.flat40_configuration_atlas import render
    from experiments.flat40_exchange_atlas import Atlas
    render(out,Atlas(study,ch),analyses)


if __name__=="__main__":
    sys.set_int_max_str_digits(0)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    run(args.manifest,args.output)
