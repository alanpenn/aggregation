"""Stage D: noded axial-segment network for the 29-H, 29-S and 31-line maps.

Records every junction that lies on an occupied boundary and classifies it by
whether the locally accessible arms around it belong to one walkable side or
to two opposite streets.
"""
import json
import math
from collections import Counter
from fractions import Fraction

import networkx as nx
from shapely.geometry import Polygon

from voronoi_app.angular import (
    _cross, _crosses_prepared, _direction, _exact_point, _inside_prepared,
    _intersections, _prepare_polygon, _ring_location,
)
from voronoi_app.axial_generator import _parts

from experiments.kilo import _common as C

OUT = C.BASE / "open-space-tangent-audit-1"
EPS = Fraction(1, 1000)


def prepare_parts(union):
    return [_prepare_polygon(Polygon(part)) for part in _parts(union) if isinstance(part, Polygon)]


def location(prepared, point):
    """+1 inside one occupied part, 0 on its boundary/edge, -1 in open space."""
    for rings in prepared:
        if _inside_prepared(point, rings):
            return 1
        # on the boundary of this part?
        for points, _, _ in rings:
            for a, b in zip(points, points[1:]):
                if (_cross(_direction(a, b), _direction(a, point)) == 0 and
                        min(a[0], b[0]) <= point[0] <= max(a[0], b[0]) and
                        min(a[1], b[1]) <= point[1] <= max(a[1], b[1])):
                    return 0
    return -1


def segment_graph(lines, selected):
    chosen = [lines[i] for i in sorted(selected)]
    points = [{line.start, line.end} for line in chosen]
    for i in range(len(chosen)):
        for j in range(i + 1, len(chosen)):
            common = _intersections(chosen[i].start, chosen[i].end, chosen[j].start, chosen[j].end)
            if common:
                points[i].update(common)
                points[j].update(common)
    graph = nx.Graph()
    for line, nodes in zip(chosen, points):
        d = _direction(line.start, line.end)
        axis = 0 if d[0] else 1
        ordered = sorted(nodes, key=lambda p: (p[axis] - line.start[axis]) / d[axis])
        for a, b in zip(ordered, ordered[1:]):
            if a != b:
                graph.add_edge(a, b)
    return graph


def step(node, nb, prepared):
    """EPS-length point along the arm node->nb and whether that point is blocked."""
    d = _direction(node, nb)
    length = math.hypot(float(d[0]), float(d[1]))
    unit = (d[0] / length, d[1] / length)
    point = tuple(node[i] + Fraction(EPS) * float(unit[i]) for i in range(2))
    return point, unit, location(prepared, point)


def crosses(prepared, a, b):
    return any(_crosses_prepared(a, b, rings) for rings in prepared)


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    lines = C.load_lines().candidates
    prepared = prepare_parts(union)

    summary = {}
    for label in ("29-H", "29-S", "31-H"):
        ids, _ = C.selected(label)
        graph = segment_graph(lines, ids)
        boundary = [n for n in graph if location(prepared, n) == 0]
        categories = Counter()
        separated = []
        for node in boundary:
            arms = {}
            for nb in graph[node]:
                point, unit, loc = step(node, nb, prepared)
                arms[nb] = {"unit": unit, "loc": loc, "point": point}
            accessible = [nb for nb, a in arms.items() if a["loc"] == -1]
            blocked = [nb for nb, a in arms.items() if a["loc"] == 1]
            boundary_arms = [nb for nb, a in arms.items() if a["loc"] == 0]
            categories["junction"] += 1
            if boundary_arms:
                categories["boundary-arm"] += 1
            through = 0
            for i in range(len(accessible)):
                for j in range(i + 1, len(accessible)):
                    if crosses(prepared, arms[accessible[i]]["point"], arms[accessible[j]]["point"]):
                        through += 1
            if len(accessible) >= 2 and through:
                categories["separated"] += 1
                separated.append({
                    "node": [str(x) for x in node],
                    "degree": graph.degree[node],
                    "accessible_arms": len(accessible),
                    "blocked_arms": len(blocked),
                    "boundary_arms": len(boundary_arms),
                    "crossing_pairs": through,
                    "neighbors": [list(map(str, nb)) for nb in graph[node]],
                })
            elif len(accessible) >= 2:
                categories["connected"] += 1
            else:
                categories["isolated"] += 1
        comps = nx.number_connected_components(graph)
        rank = graph.number_of_edges() - graph.number_of_nodes() + comps
        summary[label] = {
            "line_count": len(ids),
            "ids": ids,
            "vertices": graph.number_of_nodes(),
            "segments": graph.number_of_edges(),
            "components": comps,
            "cycle_rank": rank,
            "boundary_junctions": len(boundary),
            "categories": dict(categories),
            "separated_count": len(separated),
            "separated": separated,
        }
        print(label, summary[label]["line_count"], "lines", summary[label]["vertices"], "nodes",
              summary[label]["segments"], "segments; boundary", len(boundary),
              dict(categories), "cycle", rank)
    (OUT / "stageD.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
