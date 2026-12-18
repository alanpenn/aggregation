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
print("core", len(core), sorted(core))

# Count feasible one-for-one neighbours of the core — fast prefilter only first, then confirm.
cands = sorted(range(E.N), key=lambda c: -float(E.P.lines[c].length))
fast_feas = []
for a in sorted(core):
    for c in cands:
        if c in core:
            continue
        trial = (core - {a}) | {c}
        if E.fast_feasible(trial):
            fast_feas.append((a, c, frozenset(trial)))
print("fast-feasible one-for-one neighbours:", len(fast_feas), "time", round(time.time()-t0,1))

# Confirm with full certifier and count true feasible
true_feas = []
for a, c, t in fast_feas:
    if E.is_feasible(set(t), memo):
        true_feas.append((a, c, t))
print("TRUE-feasible one-for-one neighbours:", len(true_feas), "time", round(time.time()-t0,1))
H.save_json(OUT / "c-neighbour-count.json", {
    "core": sorted(core), "fast_feasible_count": len(fast_feas),
    "true_feasible_count": len(true_feas),
    "true_feasible": [[a, c] for a, c, t in true_feas],
    "runtime_seconds": round(time.time()-t0,1),
})
print("saved")
