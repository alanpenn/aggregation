"""Noding-invariant directed multi-line angular routing (experimental).

State = (line_id, event_index, sign). Events on each line are exact parameters:
endpoints {0,1} + exact intersection parameters with other SELECTED lines + clamped
perpendicular feet of accessible doors. Movement:
  same line, forward in sign direction  -> 0
  same line, reversal                    -> 180
  distinct lines sharing a genuine intersection point -> angle between signed parent dirs
Doorway departure/arrival attach by (line, event parameter, sign) using signed parent directions.
"""
import math
import heapq
from fractions import Fraction


class MultiLine:
    def __init__(self, lines, door_pts, door_visible_lines):
        """lines: dict id-> (start, end) exact tuples. door_pts: dict door->exact point.
        door_visible_lines: dict door -> set(line id) actually visible (access allowed).
        edges: pass via add_intersections."""
        self.lines = lines
        self.door_pts = door_pts
        self.door_vis = door_visible_lines
        self.E = {}
        self.intersect_pairs = set()

    def ldir(self, i):
        s, e = self.lines[i]
        d = (e[0] - s[0], e[1] - s[1]); n = math.sqrt(float(d[0]*d[0] + d[1]*d[1]))
        return (float(d[0]) / n, float(d[1]) / n)

    def t_of(self, i, p):
        s, e = self.lines[i]; d = (e[0]-s[0], e[1]-s[1]); L2 = d[0]*d[0] + d[1]*d[1]
        return float(((p[0]-s[0])*d[0] + (p[1]-s[1])*d[1]) / L2)

    def pt_at(self, i, t):
        s, e = self.lines[i]
        return (float(s[0]) + t*float(e[0]-s[0]), float(s[1]) + t*float(e[1]-s[1]))

    def add_intersection(self, i, j, t_i, t_j):
        self.E.setdefault(i, {0.0, 1.0}).add(round(t_i, 9))
        self.E.setdefault(j, {0.0, 1.0}).add(round(t_j, 9))
        self.intersect_pairs.add((i, j)); self.intersect_pairs.add((j, i))

    def add_foot(self, i, door):
        p = self.door_pts[door]
        t = self.t_of(i, p); tc = min(1.0, max(0.0, t))
        self.E.setdefault(i, {0.0, 1.0}).add(round(tc, 9))
        return tc

    def finalize(self):
        for i in self.lines:
            self.E.setdefault(i, {0.0, 1.0})
            self.E[i] = sorted(self.E[i])

    # ---------- routing ----------
    def _ang(self, a, b):
        x = math.atan2(a[1], a[0]); y = math.atan2(b[1], b[0]); d = abs(math.degrees(y-x)) % 360.0
        return min(d, 360.0 - d)

    def _kid(self, i, t):
        for k, tt in enumerate(self.E[i]):
            if abs(tt - t) < 1e-7:
                return k
        return None

    def _access_turn(self, door, i, t, sign):
        u = self.ldir(i); pv = (self.pt_at(i, t)[0]-self.door_pts[door][0], self.pt_at(i, t)[1]-self.door_pts[door][1])
        sl = math.hypot(pv[0], pv[1])
        if sl < 1e-9:
            return 0.0
        din = u if sign == 1 else (-u[0], -u[1])
        return self._ang(pv, din)

    def _sight_to_door(self, door, i, t, sign):
        u = self.ldir(i); x = self.pt_at(i, t)
        toq = (self.door_pts[door][0]-x[0], self.door_pts[door][1]-x[1]); sl = math.hypot(toq[0], toq[1])
        if sl < 1e-9:
            return 0.0
        din = u if sign == 1 else (-u[0], -u[1])
        return self._ang(din, toq)

    def shortest(self, o, d):
        INF = float("inf")
        dist = {}; pq = []
        # departure seeds: door o visible lines, at their foot event + all events on those lines? Use all
        # events on visible lines (any visible joining point); access cost via _access_turn.
        for i in self.door_vis.get(o, ()):
            if i not in self.E:
                continue
            for k, t in enumerate(self.E[i]):
                for s in (1, -1):
                    c = self._access_turn(o, i, t, s)
                    if c < dist.get((i, k, s), INF):
                        dist[(i, k, s)] = c; heapq.heappush(pq, (c, i, k, s))
        while pq:
            c, i, k, s = heapq.heappop(pq)
            if c > dist.get((i, k, s), INF):
                continue
            # same-line progression
            for nk in (k+1, k-1):
                if 0 <= nk < len(self.E[i]):
                    fwd = (nk > k and s == 1) or (nk < k and s == -1)
                    add = 0.0 if fwd else 180.0; ns = s if fwd else -s
                    key = (i, nk, ns)
                    if c+add < dist.get(key, INF):
                        dist[key] = c+add; heapq.heappush(pq, (c+add, i, nk, ns))
            # cross-line transfer at shared exact point
            if (i, None) in []:
                pass
            x = self.pt_at(i, self.E[i][k])
            for j in [jj for (ii, jj) in self.intersect_pairs if ii == i]:
                kk = None
                for cand_k, tt in enumerate(self.E.get(j, [])):
                    pj = self.pt_at(j, tt)
                    if abs(pj[0]-x[0]) < 1e-6 and abs(pj[1]-x[1]) < 1e-6:
                        kk = cand_k; break
                if kk is None:
                    continue
                uin = self.ldir(i) if s == 1 else (-self.ldir(i)[0], -self.ldir(i)[1])
                for s2 in (1, -1):
                    uout = self.ldir(j) if s2 == 1 else (-self.ldir(j)[0], -self.ldir(j)[1])
                    add = self._ang(uin, uout)
                    key = (j, kk, s2)
                    if c+add < dist.get(key, INF):
                        dist[key] = c+add; heapq.heappush(pq, (c+add, j, kk, s2))
        best = INF; be = None
        for i in self.door_vis.get(d, ()):
            if i not in self.E:
                continue
            for k, t in enumerate(self.E[i]):
                for s in (1, -1):
                    c = dist.get((i, k, s))
                    if c is None:
                        continue
                    add = self._sight_to_door(d, i, t, s)
                    if c+add < best:
                        best = c+add; be = (i, t, s)
        return best, be

    def reconstruct(self, o, d):
        """Return (cost, departure(join pt, sign), list of (line,t,sign) states in order, arrival)."""
        INF = float("inf")
        dist = {}; parent = {}; pq = []
        for i in self.door_vis.get(o, ()):
            if i not in self.E:
                continue
            for k, t in enumerate(self.E[i]):
                for s in (1, -1):
                    c = self._access_turn(o, i, t, s)
                    key = (i, k, s)
                    if c < dist.get(key, INF):
                        dist[key] = c; parent[key] = None; heapq.heappush(pq, (c, i, k, s))
        while pq:
            c, i, k, s = heapq.heappop(pq)
            if c > dist.get((i, k, s), INF):
                continue
            for nk in (k+1, k-1):
                if 0 <= nk < len(self.E[i]):
                    fwd = (nk > k and s == 1) or (nk < k and s == -1)
                    add = 0.0 if fwd else 180.0; ns = s if fwd else -s
                    key = (i, nk, ns)
                    if c+add < dist.get(key, INF):
                        dist[key] = c+add; parent[key] = (i, k, s); heapq.heappush(pq, (c+add, i, nk, ns))
            x = self.pt_at(i, self.E[i][k])
            for j in [jj for (ii, jj) in self.intersect_pairs if ii == i]:
                kk = None
                for cand_k, tt in enumerate(self.E.get(j, [])):
                    pj = self.pt_at(j, tt)
                    if abs(pj[0]-x[0]) < 1e-6 and abs(pj[1]-x[1]) < 1e-6:
                        kk = cand_k; break
                if kk is None:
                    continue
                uin = self.ldir(i) if s == 1 else (-self.ldir(i)[0], -self.ldir(i)[1])
                for s2 in (1, -1):
                    uout = self.ldir(j) if s2 == 1 else (-self.ldir(j)[0], -self.ldir(j)[1])
                    key = (j, kk, s2)
                    if c+self._ang(uin, uout) < dist.get(key, INF):
                        dist[key] = c+self._ang(uin, uout); parent[key] = (i, k, s); heapq.heappush(pq, (c+self._ang(uin, uout), j, kk, s2))
        best = INF; bk = None
        for i in self.door_vis.get(d, ()):
            if i not in self.E:
                continue
            for k, t in enumerate(self.E[i]):
                for s in (1, -1):
                    c = dist.get((i, k, s))
                    if c is None:
                        continue
                    v = c + self._sight_to_door(d, i, t, s)
                    if v < best:
                        best = v; bk = (i, k, s)
        # walk back
        seq = []; key = bk
        while key is not None:
            seq.append(key); key = parent.get(key)
        seq.reverse()
        return best, seq


    def all_from(self, o):
        """One Dijkstra from origin o; return array[100] of depth to each door."""
        INF = float("inf")
        dist = {}; pq = []
        for i in self.door_vis.get(o, ()):
            if i not in self.E:
                continue
            for k, t in enumerate(self.E[i]):
                for s in (1, -1):
                    c = self._access_turn(o, i, t, s); key = (i, k, s)
                    if c < dist.get(key, INF):
                        dist[key] = c; heapq.heappush(pq, (c, i, k, s))
        while pq:
            c, i, k, s = heapq.heappop(pq)
            if c > dist.get((i, k, s), INF):
                continue
            for nk in (k+1, k-1):
                if 0 <= nk < len(self.E[i]):
                    fwd = (nk > k and s == 1) or (nk < k and s == -1)
                    add = 0.0 if fwd else 180.0; ns = s if fwd else -s; key = (i, nk, ns)
                    if c+add < dist.get(key, INF):
                        dist[key] = c+add; heapq.heappush(pq, (c+add, i, nk, ns))
            x = self.pt_at(i, self.E[i][k])
            for j in [jj for (ii, jj) in self.intersect_pairs if ii == i]:
                kk = None
                for ck, tt in enumerate(self.E[i] if False else self.E.get(j, [])):
                    pj = self.pt_at(j, tt)
                    if abs(pj[0]-x[0]) < 1e-6 and abs(pj[1]-x[1]) < 1e-6:
                        kk = ck; break
                if kk is None:
                    continue
                uin = self.ldir(i) if s == 1 else (-self.ldir(i)[0], -self.ldir(i)[1])
                for s2 in (1, -1):
                    uout = self.ldir(j) if s2 == 1 else (-self.ldir(j)[0], -self.ldir(j)[1])
                    add = self._ang(uin, uout); key = (j, kk, s2)
                    if c+add < dist.get(key, INF):
                        dist[key] = c+add; heapq.heappush(pq, (c+add, j, kk, s2))
        out = [INF]*100
        for d in range(100):
            if d == o:
                out[d] = 0.0; continue
            best = INF
            for i in self.door_vis.get(d, ()):
                if i not in self.E:
                    continue
                for k, t in enumerate(self.E[i]):
                    for s in (1, -1):
                        c = dist.get((i, k, s))
                        if c is None:
                            continue
                        v = c + self._sight_to_door(d, i, t, s)
                        if v < best:
                            best = v
            out[d] = best
        return out
