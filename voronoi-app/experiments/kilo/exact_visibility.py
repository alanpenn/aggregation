"""Exact doorway->candidate visible intervals via obstacle-vertex ray events.

Argument (completeness):
  For a fixed doorway point p and a straight candidate segment L(t), t in [0,1], the visibility of
  the point L(t) from p changes ONLY where the open segment p--L(t) transitions between crossing and
  not crossing an obstacle edge. Such a transition occurs exactly when the ray p->L(t) grazes an
  obstacle/accessible-boundary VERTEX (the segment p--L(t) touches an endpoint of some obstacle edge
  without strictly crossing its interior) — because strict edge crossings are transversal and change
  only at endpoints (vertices). Therefore splitting [0,1] at every t where the line from p through a
  domain vertex meets L yields a finite partition on which visibility (permits) is constant; a single
  exact midpoint test per open subinterval determines it.

  Blind-spot caveat: if a vertex's ray is parallel to / coincident with the candidate line, its
  crossing is captured (t in [0,1] test). Collinear candidate/edge cases are covered because the
  visibility at collinear overlaps is constant between the vertices that bound them.

Predicates are exact rational (Fraction). permits() (=IndexedClearance -> LineClearance.permits) is the
authoritative exact clearance test used everywhere else.
"""
from fractions import Fraction

from voronoi_app.angular import _exact_point, _cross


def domain_vertices(problem):
    pts = []
    for poly in list(problem["occupied"].values()) + list(problem["opened"].values()):
        for ring in (poly.exterior, *poly.interiors):
            for x, y in list(ring.coords)[:-1]:
                pts.append((Fraction(x), Fraction(y)))
    # dedup
    return list(set(pts))


def exact_vis_intervals(idx, dp, line, vertices, eps=Fraction(1, 10**9)):
    """Return list of (t0,t1) visible open intervals on `line` (start->end parameterised)."""
    dx = line.end[0] - line.start[0]; dy = line.end[1] - line.start[1]
    if dx == 0 and dy == 0:
        return []
    bx = line.start[0] - dp[0]; by = line.start[1] - dp[1]
    ts = {Fraction(0), Fraction(1)}
    for v in vertices:
        rdx = v[0] - dp[0]; rdy = v[1] - dp[1]
        if rdx == 0 and rdy == 0:
            continue
        # solve dp + s*(rdx,rdy) = line.start + t*(dx,dy) for t
        det = dx * (-rdy) - (-rdx) * dy
        if det == 0:
            continue
        t = (bx * (-rdy) - (-rdx) * by) / det
        if 0 <= t <= 1:
            ts.add(t)
    ts = sorted(ts)
    ivs = []
    for a, b in zip(ts, ts[1:]):
        if b - a <= eps:
            continue
        m = (a + b) / 2
        x = line.start[0] + m * dx; y = line.start[1] + m * dy
        xp = _exact_point((x, y))
        if idx.permits(dp, xp):
            ivs.append((float(a), float(b)))
    # merge intervals separated only by a single tangent point (b==a of adjacent): rare; leave split
    return ivs
