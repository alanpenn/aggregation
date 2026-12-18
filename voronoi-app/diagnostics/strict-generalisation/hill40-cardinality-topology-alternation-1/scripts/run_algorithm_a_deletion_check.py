import sys, json, time, resource
sys.path.insert(0, "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/scripts")
import hill_engine as H
import run_experiments as R
OUT = R.OUT
P, fps = H.load_problem(); E = H.Engine(P, fps)
memo = {}
t0 = time.time()

# Reproduce A's deletion step exactly to get the 28-line map, then verify deletion-minimality.
sel = set(H.OPTIMISED32)
stats = R.new_stats()
sel = R.deletion_pass(E, sel, memo, stats)
print("after full deletion pass:", len(sel), sorted(sel))
# confirm deletion-minimal: no single removal feasible
delmin = all(not E.is_feasible(sel - {i}, memo) for i in sel)
print("deletion_minimal:", delmin)

# Full two-for-one enumeration over ALL candidates c (no restriction, no budget cap) for the
# 28-line map — this establishes true stationarity under two-for-one.
stats2 = R.new_stats()
sel2, tested, hit = R.two_for_one_pass(E, sel, memo, stats2, budget=10**9, restricted=True)
print("two-for-one restricted full: tested", tested, "budget_hit", hit, "result", len(sel2))
# also unrestricted for honesty (may be large); bounded
stats3 = R.new_stats()
sel3, tested3, hit3 = R.two_for_one_pass(E, sel, memo, stats3, budget=200000, restricted=False)
print("two-for-one unrestricted (bounded 200k): tested", tested3, "budget_hit", hit3, "result", len(sel3))

rec = R.record(E, sel, "A-28")
H.save_json(OUT / "algorithm-a-deletion-check.json", {
    "selection": sorted(sel), "cardinality": len(sel), "deletion_minimal": delmin,
    "record": rec, "fps": fps,
    "two_for_one_restricted_tested": tested, "two_for_one_restricted_result": len(sel2),
    "two_for_one_unrestricted_tested": tested3, "two_for_one_unrestricted_result": len(sel3),
    "runtime_seconds": round(time.time()-t0,1),
})
print("recorded. final md", rec["md_doorway"], "rank", rec["measured_winding_rank"])
