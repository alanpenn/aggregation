"""Optimized full-network directed angular router with path reconstruction for usage analysis.

Precomputes: indexed state ids (line, k, sign); progression edges; cross-line transfer edges at
precomputed shared exact points. Runs Dijkstra per origin and reconstructs predecessor trees.
Access via door footprints. Same cost rules as multiline_events (forward 0, reversal 180, transfer
= directed parent angle).
"""
import math
import heapq


class FastNet:
    def __init__(self, ml):
        self.ml = ml
        self.lines = list(ml.E.keys())
        self.E = ml.E
        self.ldir = {i: ml.ldir(i) for i in self.lines}
        self.pt = {i: [ml.pt_at(i, t) for t in ml.E[i]] for i in self.lines}
        # state id
        self.sid = {}
        self.nodes = []
        for i in self.lines:
            for k in range(len(self.E[i])):
                for s in (1, -1):
                    self.sid[(i, k, s)] = len(self.nodes); self.nodes.append((i, k, s))
        n = len(self.nodes)
        self.adj = [[] for _ in range(n)]
        self.turn = []  # not needed separately
        # progression edges
        for i in self.lines:
            L = len(self.E[i])
            for k in range(L):
                for s in (1, -1):
                    u = self.sid[(i, k, s)]
                    nk = k + s
                    if 0 <= nk < L:
                        self.adj[u].append((self.sid[(i, nk, s)], 0.0))
        # cross-line transfers: shared exact points -> map point -> list of (line,k)
        from collections import defaultdict
        pointmap = defaultdict(list)
        for i in self.lines:
            for k, p in enumerate(self.pt[i]):
                pointmap[(round(p[0], 6), round(p[1], 6))].append((i, k))
        self.transfer_targets = defaultdict(list)  # (i,k) -> list of (j,kk)
        for key, lst in pointmap.items():
            if len(lst) < 2:
                continue
            for (i, k) in lst:
                for (j, kk) in lst:
                    if i != j:
                        self.transfer_targets[(i, k)].append((j, kk))
        for (i, k), tgts in self.transfer_targets.items():
            for s in (1, -1):
                u = self.sid[(i, k, s)]
                uin = self.ldir[i] if s == 1 else (-self.ldir[i][0], -self.ldir[i][1])
                for (j, kk) in tgts:
                    for s2 in (1, -1):
                        uout = self.ldir[j] if s2 == 1 else (-self.ldir[j][0], -self.ldir[j][1])
                        self.adj[u].append((self.sid[(j, kk, s2)], self.ml._ang(uin, uout)))
        self.N = n

    def dijkstra(self, o):
        ml = self.ml; INF = float("inf")
        dist = [INF] * self.N; par = [-1] * self.N
        pq = []
        for i in ml.door_vis.get(o, ()):
            if i not in self.E:
                continue
            for k, t in enumerate(self.E[i]):
                for s in (1, -1):
                    c = ml._access_turn(o, i, t, s); u = self.sid[(i, k, s)]
                    if c < dist[u]:
                        dist[u] = c; pq.append((c, u))
        heapq.heapify(pq)
        adj = self.adj
        while pq:
            c, u = heapq.heappop(pq)
            if c > dist[u]:
                continue
            for (v, w) in adj[u]:
                nc = c + w
                if nc < dist[v] - 1e-12:
                    dist[v] = nc; par[v] = u; heapq.heappush(pq, (nc, v))
        return dist, par

    def door_field(self, d):
        """Min cost to reach door d from a dist array; also record best arrival state."""
        ml = self.ml; best = float("inf"); bu = -1; arr = 0.0
        return best, bu, arr

    def reduce_to_doors(self, dist, d):
        ml = self.ml; best = float("inf"); bu = -1; barr = 0.0
        for i in ml.door_vis.get(d, ()):
            if i not in self.E:
                continue
            for k, t in enumerate(self.E[i]):
                for s in (1, -1):
                    u = self.sid[(i, k, s)]; c = dist[u]
                    if c == float("inf"):
                        continue
                    a = ml._sight_to_door(d, i, t, s)
                    if c + a < best:
                        best = c + a; bu = u; barr = a
        return best, bu, barr
