"""Vector maps, histograms and empirical distribution functions."""
import csv
from itertools import combinations
from unittest.mock import patch

import networkx as nx

import numpy as np
import pymupdf
from matplotlib.collections import LineCollection, PolyCollection
from voronoi_app.syntax_colours import SyntaxScale, masked_values

from experiments import flat40_configuration as configuration
from experiments.flat40_configuration import MEASURES
from experiments.flat40_maximal_convex_axial import save
from experiments.flat40_exchange_atlas import combine, page, plot_pdf, xy
from experiments.occupied_vertex_pruning import read

LABELS = {"degree":"Connectivity","depth":"Mean depth","integration":"Integration",
          "choice":"Choice (normalised)","area":"Area"}


def supplementary_statistics(out, analyses):
    data = read(out/"31-H-segment.json")
    graph = nx.Graph()
    graph.add_nodes_from(row["id"] for row in data["nodes"])
    graph.add_edges_from((e["source"], e["target"], e) for e in data["edges"])
    old = {int(i):r for i,r in analyses["31-H-angular"]["per_node"].items()}
    results = {}
    for scale in (10**9, 10**11):
        states = nx.DiGraph()
        states.add_nodes_from(tuple(v) for v in data["angular_states"])
        for row in data["angular_transitions"]:
            a,b = tuple(row["source"]),tuple(row["target"])
            states.add_edge(a,b,units=round(scale*graph[a[0]][b[0]]["angle_radians"]))
        with patch.object(configuration,"SCALE",scale):
            result = configuration.measure(graph,states)
        new = result["per_node"]
        results[str(scale)] = {
            "max_abs_depth_difference":max(abs(old[i]["depth"]-new[i]["depth"]) for i in graph),
            "max_abs_normalised_choice_difference":max(abs(old[i]["choice"]-new[i]["choice"]) for i in graph),
            "intelligibility":result["full"]["intelligibility"]}
    save(out,"angular-precision-sensitivity",results)
    save(out,"graph-correlations",{name:{f"{a} ~ {b}":configuration.correlation(
        [row[a] for row in r["per_node"].values()],[row[b] for row in r["per_node"].values()])
        for a,b in combinations(MEASURES,2)} for name,r in analyses.items()})


def draw_scores(ax, stored, values, scale, mode):
    if mode == "centroids":
        x,y=zip(*(xy(n["centroid"]) for n in stored))
        return ax.scatter(x,y,c=[scale.rgba(v) for v in values],s=12,
                          linewidths=.2,edgecolors="white",zorder=7)
    shapes=[[xy(p) for p in n["points"]] for n in stored]
    artist=(PolyCollection(shapes,alpha=.27,linewidths=.22,edgecolors="#24566d",
                           cmap=scale.cmap,norm=scale.norm,zorder=4) if mode=="polygons"
            else LineCollection(shapes,linewidths=1.35,cmap=scale.cmap,norm=scale.norm,zorder=6))
    artist.set_array(masked_values(values))
    ax.add_collection(artist)
    return artist


def render(out,atlas,analyses,*, shared_scale=False, render_only=False):
    if not render_only:
        supplementary_statistics(out,analyses)
    pages = []
    def publish(title,fig):
        path = out/f"{len(pages)+1:02d}.pdf"
        plot_pdf(path,[fig])
        pages.append((title,path))

    with (out/"comparison.csv").open("w",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("graph","nodes","edges","components","cycle_rank","largest_share",*MEASURES,
                         "intelligibility","zero_choice_fraction"))
        for name,result in analyses.items():
            full=result["full"]
            writer.writerow((name,*(result[k] for k in ("nodes","edges","components","cycle_rank","largest_share")),
                             *(full["statistics"][k].get("mean") for k in MEASURES),
                             full["intelligibility"]["r"],full["zero_choice_fraction"]))

    for name,result in analyses.items():
        nodes=result["per_node"]
        fig,axs=page(f"{name} | distributions","Solid line is the empirical CDF · Bars show node counts",4)
        for ax,key in zip(axs,MEASURES):
            data=sorted(n[key] for n in nodes.values() if n[key] is not None)
            if data:
                ax.hist(data,bins=min(24,max(4,len(data)//5)),color="#377d98",alpha=.65)
                twin=ax.twinx()
                twin.step([data[0],*data],[0,*np.arange(1,len(data)+1)/len(data)],
                          where="post",color="#8d492e",linewidth=1.6)
                twin.set_ylim(0,1.04)
                twin.set_yticks([0,.5,1])
            ax.set_title(LABELS[key])
        publish(f"{name} histogram and empirical CDF",fig)

    for name in ("34-H","31-H","29-H","29-S","convex"):
        is_convex=name=="convex"
        modes=("centroids","polygons") if is_convex else ("axial","segment")
        for mode in modes:
            source=name if is_convex else f"{name}-{mode}"
            stored=read(out/f"{source}.json")["nodes"]
            record=analyses[source]["per_node"]
            angular=analyses.get(f"{name}-angular",{}).get("per_node",{})
            if mode=="segment":
                fields=((record,"integration","Topological integration"),
                        (angular,"depth","Angular depth (rad)"),(angular,"choice","Angular choice"))
            elif is_convex:
                areas={n["id"]:{"area":float(xy((n["area"],"0"))[0])} for n in stored}
                fields=tuple((record,k,LABELS[k]) for k in ("degree","integration","choice"))+((areas,"area","Polygon area"),)
            else:
                fields=tuple((record,k,LABELS[k]) for k in ("degree","integration","choice"))
            fig,axs=page(f"{name} | {mode}","Original numbered building footprints and study boundary",len(fields))
            for ax,(data,field,title) in zip(axs,fields):
                atlas.base(ax)
                values=[data.get(n["id"], data.get(str(n["id"])))[field] for n in stored]
                scale_values = values
                if shared_scale and not is_convex:
                    family = "angular" if data is angular else mode
                    scale_values = [r[field] for key,result in analyses.items()
                                    if key.endswith(f"-{family}") for r in result["per_node"].values()]
                scale = SyntaxScale(scale_values)
                draw_scores(ax,stored,values,scale,mode)
                ax.set_title(title,fontsize=10)
                scale.colorbar(fig,ax,title,fraction=.05,pad=.06,orientation="horizontal")
            if name in ("31-H", "convex"):
                for extension in ("png", "svg"):
                    fig.savefig(out/f"{name}-{mode}.{extension}", dpi=160)
            publish(f"{name} spatial {mode}",fig)
    result=out/"flat40-configurational-atlas.pdf"
    combine(result,pages)
    with pymupdf.open(result) as pdf:
        if len(pdf)!=len(pages) or any(pg.get_images() for pg in pdf):
            raise ValueError("Atlas must contain only vector graphics.")


def main():
    """Redraw a saved experiment without recalculating its numerical results."""
    import argparse
    from pathlib import Path
    from shutil import copy2
    import sys

    from experiments.flat40_exchange_atlas import Atlas
    from experiments.near_collinear_consolidation import verified_study

    sys.set_int_max_str_digits(0)
    cli = argparse.ArgumentParser(description=main.__doc__)
    for name in ("manifest", "source", "output"):
        cli.add_argument("--"+name, type=Path, required=True)
    cli.add_argument("--shared-scale", action="store_true")
    args = cli.parse_args()
    study,ch,_,_ = verified_study(args.manifest)
    args.output.mkdir(parents=True,exist_ok=False)
    for path in args.source.glob("*.json"):
        copy2(path,args.output/path.name)
    analyses = read(args.output/"measures.json")
    render(args.output,Atlas(study,ch),analyses,shared_scale=args.shared_scale,render_only=True)


if __name__ == "__main__":
    main()
