import sys, json, time, itertools
sys.path.insert(0, "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/scripts")
import hill_engine as H
import run_experiments as R
import numpy as np
OUT = R.OUT
P, fps = H.load_problem(); E = H.Engine(P, fps)
memo = {}
t0 = time.time()

core = set(H.OPTIMISED32)
core = set(R.deletion_pass(E, core, memo, {**R.new_stats()}))
core = set(R.deletion_pass(E, core, memo, {**R.new_stats()}))
lines = sorted(core)
uniq_by_line = E.uniq_regions_by_line(core)
region_to_lines = {r: [c for c in E.region_of[r] if c not in core] for r in range(E.nregions)}
nonselected = [c for c in range(E.N) if c not in core]

# Efficient three-for-two: S - {a,b,c} + {d,e}.
# For a triple, need = regions uniquely covered by a,b,c. d,e together must cover 'need'.
# Enumerate d in candidates covering some need region; then e must cover need - covered_by(d).
# Additionally the base keep|{d} must be extendable; use fast region/door coverage on trial.
triples = list(itertools.combinations(lines, 3))
def uniq_count(t): return sum(1 for x in t if x in uniq_by_line and uniq_by_line[x])
triples.sort(key=lambda t: (-uniq_count(t), t))

BUDGET = 6000000
tested = 0
accepted = []
triples_full = 0
budget_hit = False

need_region_sets = {}
for tri in triples:
    need = set()
    for x in tri:
        need |= uniq_by_line.get(x, set())
    need_region_sets[tri] = need

def covers_all(cand_lines, need):
    if not need: return True
    cov = set()
    for c in cand_lines: cov |= set(P.cand_regions[c])
    return need <= cov

for tri in triples:
    need = need_region_sets[tri]
    keep = core - set(tri)
    # candidate d: lines (not in keep) covering at least one need region (or all lines if need empty)
    if need:
        cand_d = sorted({c for r in need for c in region_to_lines.get(r, []) if c not in keep})
    else:
        cand_d = nonselected
    found = False
    complete_this = True
    for d in cand_d:
        if d in keep: continue
        # remaining need after d
        rem_need = need - set(P.cand_regions[d])
        # candidate e: cover rem_need; if empty, any line
        if rem_need:
            cand_e = sorted({c for r in rem_need for c in region_to_lines.get(r, []) if c not in keep and c != d})
        else:
            cand_e = nonselected
        for e in cand_e:
            if e in keep or e == d: continue
            tested += 1
            if tested >= BUDGET:
                budget_hit = True; complete_this = False; break
            trial = keep | {d, e}
            if E.fast_feasible(trial):
                if E.is_feasible(trial, memo):
                    accepted.append({"three_for_two": {"out": list(tri), "in": [d, e]},
                                     "final_cardinality": len(trial), "final_selection": sorted(trial),
                                     "final_md": E.md_doorway_fast(trial)})
                    found = True; break
        if found or budget_hit: break
    if complete_this: triples_full += 1
    if found or budget_hit: break
    if tested and tested % 1000000 < 5000:
        print(f"tested={tested} triples_full={triples_full}/{len(triples)} t={round(time.time()-t0,0)}", flush=True)

print("3-for-2: tested", tested, "triples_full", triples_full, "/", len(triples),
      "accepted", len(accepted), "budget_hit", budget_hit, "time", round(time.time()-t0,1))
H.save_json(OUT / "three-for-two-diagnostic.json", {
    "kind": "direct three-for-two (optional diagnostic; NOT Experiment C)",
    "core": sorted(core), "budget": BUDGET, "tested": tested, "triples_total": len(triples),
    "triples_fully_tested": triples_full, "budget_hit": budget_hit, "accepted": accepted,
    "runtime_seconds": round(time.time()-t0,1),
    "completeness": ("COMPLETE over all triples with coverage-pruned {d,e} candidates"
                     if (not budget_hit and triples_full == len(triples))
                     else "budget-limited / priority-ordered; coverage-pruned {d,e}")})
print("saved")
