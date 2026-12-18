import sys, json, time
sys.path.insert(0, "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/scripts")
import hill_engine as H
import run_experiments as R
OUT = R.OUT
P, fps = H.load_problem(); E = H.Engine(P, fps)
memo = {}
t0 = time.time()

core = R.deletion_pass(E, set(H.OPTIMISED32), memo, {**R.new_stats()})
core = set(R.deletion_pass(E, core, memo, {**R.new_stats()}))
cands = sorted(range(E.N), key=lambda c: -float(E.P.lines[c].length))

# Rebuild the 308 feasible neighbours from saved record to avoid recompute
cnt = json.load(open(OUT / "c-neighbour-count.json"))
feas_list = [tuple(x) for x in cnt["true_feasible"]]  # (a, c)
# reconstruct neighbour selections
neighbours = []
for a, c in feas_list:
    neighbours.append(((core - {a}) | {c}))
print("neighbours", len(neighbours))

PER_NEIGHBOUR_CAP = 3000
escapes = []
total_tested = 0
for ni, Sp in enumerate(neighbours):
    Sp = set(Sp)
    uniq = E.uniq_regions_by_line(Sp)
    tested = 0
    found = False
    for a in sorted(Sp):
        for b in sorted(Sp):
            if b <= a: continue
            keep = Sp - {a, b}
            for c2 in E.two_for_one_candidates(Sp, a, b, uniq):
                tested += 1; total_tested += 1
                if tested >= PER_NEIGHBOUR_CAP:
                    break
                trial = keep | {c2}
                if E.fast_feasible(trial) and E.is_feasible(trial, memo):
                    escapes.append({"intermediate": sorted(Sp), "two_for_one": {"out": [a, b], "in": c2},
                                    "final_cardinality": len(trial), "final_selection": sorted(trial),
                                    "final_md": E.md_doorway_fast(trial)})
                    found = True
                    break
            if found or tested >= PER_NEIGHBOUR_CAP: break
        if found or tested >= PER_NEIGHBOUR_CAP: break
    if (ni+1) % 50 == 0:
        print(f"neighbour {ni+1}/{len(neighbours)} tested_total={total_tested} escapes={len(escapes)} t={round(time.time()-t0,0)}", flush=True)

print("two-for-one escapes:", len(escapes), "total tested", total_tested, "time", round(time.time()-t0,1))
H.save_json(OUT / "c-twoforone-escape.json", {"per_neighbour_cap": PER_NEIGHBOUR_CAP,
    "neighbours": len(neighbours), "total_tested": total_tested, "escapes": escapes,
    "runtime_seconds": round(time.time()-t0,1),
    "note": "Bounded per-neighbour two-for-one; not a complete two-for-one enumeration of every neighbour."})
print("saved")
