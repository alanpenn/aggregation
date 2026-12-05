"""Certificate soundness: local-row certificate vs full matrix equality over all 379 exchanges."""
import json
import networkx as nx

from experiments.kilo.landscape_ctx import Context, SEL28, EXP
from voronoi_app.exact_axial import candidate_graph
from experiments.kilo.invariance_common import doorway_visibility

OUT = EXP.parent / "axial-depth-equivalence-1"
INV = EXP.parent / "axial-configurational-invariance-1"


def main():
    ctx = Context()
    door = json.load(open(INV / "doorway-depth-matrices.json"))
    meas = json.load(open(INV / "axial-graph-measures.json"))
    keys = list(meas)
    base = next(k for k in keys if meas[k]["is_base"])
    baseids = meas[base]["ids"]; baseM = door[base]
    visB = doorway_visibility(ctx, [ctx.pool[i] for i in baseids])
    visB_ids = [set(baseids[j] for j in s) for s in visB]
    tp = fp = tn = fn = 0
    res = []
    for k in keys:
        if k == base:
            continue
        ids = meas[k]["ids"]; g = candidate_graph([ctx.pool[i] for i in ids])
        visk = doorway_visibility(ctx, [ctx.pool[i] for i in ids])
        visk_ids = [set(ids[j] for j in s) for s in visk]
        changed = [i for i in range(100) if visB_ids[i] != visk_ids[i]]
        full_equal = all(door[k][i][j] == baseM[i][j] for i in range(100) for j in range(100))
        dk = dict(nx.all_pairs_shortest_path_length(g))

        def sd(Si, Sq):
            best = None
            for a in Si:
                da = dk.get(a, {})
                for b in Sq:
                    dd = da.get(b)
                    if dd is not None and (best is None or dd < best):
                        best = dd
            return best
        local_equal = True
        for i in changed:
            Si = visk[i]
            for q in range(100):
                if q == i:
                    continue
                if sd(Si, visk[q]) != baseM[i][q]:
                    local_equal = False
                    break
            if not local_equal:
                break
        if full_equal and local_equal:
            tp += 1; res.append((k, "TP"))
        elif not full_equal and not local_equal:
            tn += 1
        elif local_equal and not full_equal:
            fp += 1; res.append((k, "FP"))
        else:
            fn += 1; res.append((k, "FN"))
    out = {"TP": tp, "TN": tn, "FP": fp, "FN_conservative": fn, "sound": fp == 0,
           "FP_keys": [k for k, c in res if c == "FP"],
           "FN_keys": [k for k, c in res if c == "FN"],
           "note": "local-row certificate: matrix preserved iff changed-door rows match old matrix. "
                   "FP would mean an unsafe shortcut; FN only means conservative rejection (acceptable)."}
    json.dump(out, open(OUT / "certificate-validation.json", "w"), indent=1)
    print("RESULT", out, flush=True)


if __name__ == "__main__":
    main()
