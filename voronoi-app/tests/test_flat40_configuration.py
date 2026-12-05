from fractions import Fraction as F
from math import pi
from types import SimpleNamespace

import networkx as nx
import pytest

from experiments.flat40_configuration import line_graph, measure, polygon_graph, segments
from voronoi_app.angular import angular_turn_cost


def point(x,y):
    return F(x),F(y)


def line(i,a,b):
    return SimpleNamespace(line_id=i,start=point(*a),end=point(*b))


def test_exact_axial_junction_and_directed_segment_turns():
    lines = [line(20,(0,0),(2,0)),line(19,(1,0),(1,1)),line(8,(0,2),(2,2))]
    graph = line_graph(lines)
    assert set(graph.edges)=={(20,19)}
    assert graph[20][19]["points"]==[["1","0"]]
    segment,states=segments(lines[:2])
    assert len(segment)==3 and segment.number_of_edges()==3
    weights=sorted(d["angle_radians"] for _,_,d in segment.edges(data=True))
    assert weights==[0,pi/2,pi/2]
    straight=next((a,b) for a,b,d in segment.edges(data=True) if not d["angle_units"])
    assert sum(1 for a,b in states.edges if {a[0],b[0]}==set(straight))==2
    assert angular_turn_cost((1,0),(0,1))==1
    r=measure(segment,states)["per_node"]
    assert sorted(d["depth"] for d in r.values())==pytest.approx([pi/4,pi/4,pi/2])
    assert all(d["choice_raw"]==0 for d in r.values())


def test_angular_three_segment_chain_and_collinear_continuation():
    g,s=segments([line(1,(0,0),(1,0)),line(2,(1,0),(2,0)),line(3,(2,0),(2,1))])
    middle=next(i for i,d in g.nodes(data=True) if d["owners"]==[2])
    a=measure(g,s)["per_node"]
    assert a[middle]["choice_raw"]==1
    assert a[middle]["depth"]==pytest.approx(pi/4)
    assert sum(v["choice_raw"] for v in a.values())==1


def test_convex_overlap_excludes_edges_and_vertices():
    def rect(x,y,X,Y):
        return [point(x,y),point(X,y),point(X,Y),point(x,Y)]
    g=polygon_graph({"a":rect(0,0,2,2),"b":rect(1,1,3,3),
                     "edge":rect(-2,0,0,2),"vertex":rect(2,-2,4,0)})
    assert list(g.edges)==[("a","b")]
    assert g["a"]["b"]["area"]=="1"
    assert g.nodes["a"]["mean_local_multiplicity"]=="5/4"


def test_cycle_star_and_disconnected_analytic_values():
    square=measure(nx.cycle_graph(4))
    assert square["cycle_rank"]==1
    assert all(r["depth"]==F(4,3) or r["depth"]==pytest.approx(4/3)
               for r in square["per_node"].values())
    assert all(r["choice_raw"]==.5 for r in square["per_node"].values())
    assert square["full"]["intelligibility"]["r"] is None
    g=nx.star_graph(4)
    g.add_node(9)
    star=measure(g)
    assert star["component_sizes"]==[5,1]
    assert star["per_node"][9]["depth"] is None
    assert star["per_node"][0]["choice_raw"]==6
    assert star["per_node"][0]["choice"]==1
    assert star["per_node"][0]["integration"]==1/2
    assert star["largest"]["statistics"]["degree"]["count"]==5


def test_angular_ties_split_between_distinct_physical_paths():
    g, states = segments([line(1,(0,0),(1,0)),line(2,(1,0),(1,1)),
                          line(3,(1,1),(0,1)),line(4,(0,1),(0,0))])
    rows = measure(g,states)["per_node"]
    assert all(row["choice_raw"] == .5 for row in rows.values())
    assert all(row["depth"] == pytest.approx(2*pi/3) for row in rows.values())


def test_project_measures_agree_on_connected_graph():
    from voronoi_app.analysis import ChoiceMeasure, ConnectivityMeasure, IntegrationMeasure, MeanDepthMeasure

    g = nx.path_graph(5)
    representation = SimpleNamespace(nodes=list(g), edges=list(g.edges))
    values = measure(g)["per_node"]
    for name, engine in (("degree",ConnectivityMeasure()),("depth",MeanDepthMeasure()),
                         ("integration",IntegrationMeasure()),("choice",ChoiceMeasure())):
        reference = engine.compute(representation)
        assert {n:row[name] for n,row in values.items()} == pytest.approx(reference)
