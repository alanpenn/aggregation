import sys, json, time, resource
sys.path.insert(0, "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/scripts")
import hill_engine as H
import run_experiments as R
OUT = R.OUT
P, fps = H.load_problem(); E = H.Engine(P, fps)
memo = {}
t0 = time.time()

# Experiment B: independent start from the ORIGINAL historical 32-line topologically optimised map.
sel = set(H.OPTIMISED32)
stats = R.new_stats()
start = R.record(E, sel, "B start (original 32)")
history = [{"step": "start", "cardinality": len(sel), "md_doorway": start["md_doorway"]}]

# Step 1: deletion + two-for-one to stationary
sel = R.deletion_pass(E, sel, memo, stats)
history.append({"step": "after deletion", "cardinality": len(sel), "md_doorway": E.md_doorway_fast(sel)})
sel, _t, _h = R.two_for_one_pass(E, sel, memo, stats, budget=200000)
sel = R.deletion_pass(E, sel, memo, stats)
history.append({"step": "after two-for-one+delete", "cardinality": len(sel), "md_doorway": E.md_doorway_fast(sel)})

# Steps 2-5: alternate depth optimisation and cardinality reduction.
budget_of1 = 300000
for outer in range(6):
    n_before = len(sel)
    md_before = E.md_doorway_fast(sel)
    sel, acc, cur = R.one_for_one_depth(E, sel, memo, stats, budget_of1, cur_md=md_before)
    history.append({"step": f"depth-opt round {outer+1}", "cardinality": len(sel),
                    "md_doorway": cur, "one_for_one_accepted": len(acc)})
    # Step 3: after depth improvements, retry cardinality reduction
    n1 = len(sel)
    sel_before_del = set(sel)
    sel = R.deletion_pass(E, sel, memo, stats)
    sel, _t, _h = R.two_for_one_pass(E, sel, memo, stats, budget=60000)
    sel = R.deletion_pass(E, sel, memo, stats)
    history.append({"step": f"cardinality round {outer+1}", "cardinality": len(sel),
                    "md_doorway": E.md_doorway_fast(sel)})
    if len(sel) == n_before and len(acc) == 0:
        break

final = R.record(E, sel, "B final")
out = {
    "algorithm": "B_alternating",
    "start": start,
    "final": final,
    "history": history,
    "stats": {k: v for k, v in stats.items() if k != "accepted"},
    "accepted": stats["accepted"],
    "fps": fps,
    "runtime_seconds": round(time.time()-t0, 1),
    "peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, 0),
}
H.save_json(OUT / "algorithm-b-results.json", out)
print("B done: start 32 -> final", len(sel), "md", final["md_doorway"], "rank", final["measured_winding_rank"], "time", out["runtime_seconds"])
for h in history:
    print(" ", h)
