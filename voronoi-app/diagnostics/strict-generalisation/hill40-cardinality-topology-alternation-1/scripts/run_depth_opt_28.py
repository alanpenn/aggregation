import sys, json, time
sys.path.insert(0, "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/scripts")
import hill_engine as H
import run_experiments as R
OUT = R.OUT
P, fps = H.load_problem(); E = H.Engine(P, fps)
memo = {}

# The 28-line A/B map
SEL28 = [206, 207, 376, 420, 435, 471, 543, 564, 591, 615, 633, 732, 777, 828, 873, 921,
         1028, 1039, 1049, 1072, 1075, 1195, 1263, 1288, 1342, 1362, 1382, 1490]
sel = set(SEL28)
cur = E.md_doorway_fast(sel)
print("start md", cur)

# Complete one-for-one depth sweep: test ALL (a in sel) x (c not in sel) once, record best
# feasible depth-improving move. Use fast prefilter; confirm with full certifier only on
# fast-feasible improving candidates.
t0 = time.time()
cands = sorted(range(E.N), key=lambda c: -float(E.P.lines[c].length))
best = None
tested = 0
feasible_count = 0
improving = []
for a in sorted(sel):
    for c in cands:
        if c in sel:
            continue
        tested += 1
        trial = (sel - {a}) | {c}
        if not E.fast_feasible(trial):
            continue
        feasible_count += 1
        md = E.md_doorway_fast(trial)
        if md < cur - 1e-12:
            improving.append((md, a, c))
print("full one-for-one sweep tested", tested, "fast_feasible", feasible_count,
      "improving", len(improving), "time", round(time.time()-t0,1))
improving.sort()
print("best improving moves:", improving[:5])

# If improving exist, greedily apply the full sequence (complete-neighbourhood descent).
accepted = []
while True:
    if not improving:
        break
    md, a, c = improving[0]
    trial = (sel - {a}) | {c}
    if E.is_feasible(trial, memo):
        sel = trial; cur = md
        accepted.append({"out": a, "in": c, "md": md})
        # recompute improving set from new map (complete sweep)
        improving = []
        for a2 in sorted(sel):
            for c2 in cands:
                if c2 in sel:
                    continue
                tr = (sel - {a2}) | {c2}
                if not E.fast_feasible(tr):
                    continue
                m2 = E.md_doorway_fast(tr)
                if m2 < cur - 1e-12:
                    improving.append((m2, a2, c2))
        improving.sort()
    else:
        improving = improving[1:]

final = R.record(E, sel, "depth-optimised 28")
out = {
    "start_md": cur if not accepted else None,
    "final": final, "accepted": accepted,
    "full_sweep_tested": tested, "fast_feasible": feasible_count,
    "runtime_seconds": round(time.time()-t0,1), "fps": fps,
    "note": "Complete one-for-one depth descent on the 28-line map (full neighbourhood sweeps).",
}
H.save_json(OUT / "depth-opt-28-results.json", out)
print("depth-opt 28 final md", final["md_doorway"], "accepted", len(accepted), "rank", final["measured_winding_rank"])
