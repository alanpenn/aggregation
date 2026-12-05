"""Complete doorway-isovist angular access model.

J(p,l) = l ∩ I(p): visible sub-intervals of line l from door p, computed by exact
clearance refinement (IndexedClearance.permits) with bisection to exact visibility-change
points. Access-turn at join x: angle(x-p, line direction). Finite events: interval endpoints,
perpendicular foot, occupied-edge/node crossings, and interior candidate intersections.
Angular network: noded directed segments, straight=0, turn=|dtheta|, reversal=180.
"""
import math
from fractions import Fraction
from collections import defaultdict
from voronoi_app.angular import _intersections, _exact_point


def F(x):
    return Fraction(float(x)).limit_denominator(10**9)


def X(p):
    return _exact_point((F(p[0]), F(p[1])))


def unit(d):
    L = math.hypot(float(d[0]), float(d[1]))
    return (float(d[0]) / L, float(d[1]) / L) if L else (0.0, 0.0)


def ang(a, b):
    x = math.atan2(a[1], a[0]); y = math.atan2(b[1], b[0]); d = abs(math.degrees(y - x)) % 360.0
    return min(d, 360.0 - d)


def pt_on(l, t):
    return (l.start[0] + t * (l.end[0] - l.start[0]), l.start[1] + t * (l.end[1] - l.start[1]))


def visible_intervals(idx, dp, l, N0=96, refine=45, min_len=1e-9):
    def vis(t):
        return idx.permits(dp, X(pt_on(l, t)))
    ts = [i / N0 for i in range(N0 + 1)]
    flags = [vis(t) for t in ts]
    ivs = []
    i = 0
    while i < N0:
        if flags[i]:
            k = i
            while k < N0 and flags[k + 1]:
                k += 1
            a = ts[i]; b = ts[k + 1] if k + 1 <= N0 else ts[N0]
            if i > 0 and not flags[i - 1]:
                lo, hi = ts[i - 1], ts[i]
                for _ in range(refine):
                    m = (lo + hi) / 2; (hi if vis(m) else lo) if False else None
                    if vis(m): hi = m
                    else: lo = m
                a = hi
            if k + 1 <= N0 and k + 1 < len(ts) and not flags[k + 1]:
                lo, hi = ts[k], ts[k + 1]
                for _ in range(refine):
                    m = (lo + hi) / 2
                    if vis(m): lo = m
                    else: hi = m
                b = lo
            if b - a > min_len:
                ivs.append((a, b))
            i = k + 1
        else:
            i += 1
    return ivs
