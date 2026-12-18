import sys, json, time
sys.path.insert(0, "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/scripts")
import hill_engine as H
import run_experiments as R
OUT = R.OUT
P, fps = H.load_problem(); E = H.Engine(P, fps)
memo = {}
stats = R.new_stats()
t0 = time.time()

core = R.deletion_pass(E, set(H.OPTIMISED32), memo, stats)
core = R.deletion_pass(E, core, memo, stats)
cands = sorted(range(E.N), key=lambda c: -float(E.P.lines[c].length))

# Enumerate TRUE-feasible one-for-one neighbours (recompute; memo may not have them)
fast_feas = []
for a in sorted(core):
    for c in cands:
        if c in core: continue
        trial = (core - {a}) | {c}
        if E.fast_feasible(trial):
            fast_feas.append((a, c, trial))
feasible_neigh = [(a, c, t) for a, c, t in fast_feas if E.is_feasible(t, memo)]
print("feasible neighbours", len(feasible_neigh), "t", round(time.time()-t0,1))

# C-escape via single-line deletion: for each feasible neighbour Sp, is any single deletion feasible?
hits = []
for a, c, Sp in feasible_neigh:
    Sp = set(Sp)
    for i in sorted(Sp):
        if E.is_feasible(Sp - {i}, memo):
            hits.append({"one_for_one": {"out": a, "in": c},
                         "intermediate_md": E.md_doorway_fast(Sp),
                         "delete": i,
                         "final_cardinality": len(Sp) - 1,
                         "final_selection": sorted(Sp - {i}),
                         "final_md": E.md_doorway_fast(Sp - {i})})
            break
print("deletion escapes found:", len(hits), "time", round(time.time()-t0,1))
H.save_json(OUT / "c-deletion-escape.json", {"core": sorted(core),
    "feasible_neighbours": len(feasible_neigh), "deletion_escapes": hits,
    "runtime_seconds": round(time.time()-t0,1)})
print("saved")
