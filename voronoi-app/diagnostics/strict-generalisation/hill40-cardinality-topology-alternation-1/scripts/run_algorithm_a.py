import sys, json, time, resource
sys.path.insert(0, "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/scripts")
import hill_engine as H
import run_experiments as R

OUT = R.OUT
t0 = time.time()
P, fps = H.load_problem(); E = H.Engine(P, fps)
sel = set(H.OPTIMISED32)
memo = {}
stats = R.new_stats()

start = R.record(E, sel, "optimised-32 start")
# Experiment A: deletion then two-for-one, repeated, with a generous but finite budget.
sel = R.deletion_pass(E, sel, memo, stats)
after_del = len(sel)
# multiple full two-for-one rounds with fresh budgets, until stationary or explicit cap
rounds = 0
budget = 60000
while True:
    rounds += 1
    n0 = len(sel)
    sel, tested, hit = R.two_for_one_pass(E, sel, memo, stats, budget)
    sel = R.deletion_pass(E, sel, memo, stats)
    if len(sel) == n0 or rounds > 30:
        break

final = R.record(E, sel, "A final")
# completeness: was the whole two-for-one neighbourhood enumerated without budget exhaustion?
complete = not stats.get("two_for_one_budget_hit", False) and len(sel) == n0
out = {
    "algorithm": "A_direct_reduction",
    "start": start,
    "after_deletion_cardinality": after_del,
    "final": final,
    "stats": {k: v for k, v in stats.items() if k != "accepted"},
    "accepted": stats["accepted"],
    "neighbourhood_complete": complete,
    "budget_per_round": budget,
    "rounds": rounds,
    "fps": fps,
    "runtime_seconds": round(time.time() - t0, 1),
    "peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 0),
}
H.save_json(OUT / "algorithm-a-results.json", out)
print("A done: start", len(H.OPTIMISED32), "-> final", len(sel), "complete", complete,
      "two_for_one_tested", stats["two_for_one_tested"], "time", out["runtime_seconds"])
print("final md", final["md_doorway"], "rank", final["measured_winding_rank"])
