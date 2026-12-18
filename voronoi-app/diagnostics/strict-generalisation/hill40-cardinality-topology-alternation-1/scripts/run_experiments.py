"""Hill 40 alternating cardinality/topology experiment driver.

Runs Experiments A, B, C and the optional direct three-for-two diagnostic from the frozen
historical references, with deterministic ordering, explicit budgets, memoisation and
resumable checkpoints. Modifies NO production code and NO frozen reference records.

Usage:
  python run_experiments.py --which A|B|C|threefor --budget N
"""
import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OUT / "scripts"))
import hill_engine as H

OUT_JSON = OUT


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    line = f"[{_now()}] {msg}"
    print(line, flush=True)
    with open(OUT / "run.log", "a") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------------------
# Cardinality-reduction primitives (shared by A, B, C)
# ---------------------------------------------------------------------------
def deletion_pass(E, sel, memo, stats):
    """Remove any single line while F1-F5 holds; repeat to local stationary. Records counts."""
    sel = set(sel)
    changed = True
    while changed:
        changed = False
        for i in sorted(sel):
            stats["attempts"] += 1
            trial = sel - {i}
            if not trial:
                continue
            stats["trials_distinct"] += 1
            if E.is_feasible(trial, memo):
                sel = trial
                stats["accepted_deletions"] += 1
                stats["accepted"].append({"kind": "delete", "out": [i], "in": [],
                                          "cardinality": len(sel)})
                changed = True
                break
    return sel


def two_for_one_pass(E, sel, memo, stats, budget, restricted=True):
    """S - {a,b} + {c}: one fewer line, F1-F5 holds. Deterministic ordering, budgeted.

    When `restricted` is True, candidate c is limited to lines that cover every region
    uniquely covered by a or b (a necessary condition for F1); this is a conservative superset
    of F1-valid replacements. The pair is additionally pruned if the winding rank of the kept
    set can never reach `required` with a single addition (fast rank upper bound).
    """
    sel = set(sel)
    tested = 0
    improved = True
    budget_hit = False
    while improved and tested < budget:
        improved = False
        pairs = [(a, b) for a in sorted(sel) for b in sorted(sel) if b > a]
        uniq_by_line = E.uniq_regions_by_line(sel) if restricted else None
        for (a, b) in pairs:
            keep = sel - {a, b}
            if restricted:
                cs = E.two_for_one_candidates(sel, a, b, uniq_by_line)
            else:
                cs = [c for c in range(E.N) if c not in sel]
            for c in cs:
                tested += 1
                stats["attempts"] += 1
                if tested >= budget:
                    budget_hit = True
                    break
                trial = keep | {c}
                stats["trials_distinct"] += 1
                if E.is_feasible(trial, memo):
                    sel = trial
                    stats["accepted_two_for_one"] += 1
                    stats["accepted"].append({"kind": "two_for_one", "out": [a, b], "in": [c],
                                              "cardinality": len(sel)})
                    improved = True
                    break
            if improved or tested >= budget:
                break
    stats["two_for_one_tested"] += tested
    stats.setdefault("two_for_one_budget_hit", False)
    stats["two_for_one_budget_hit"] = stats["two_for_one_budget_hit"] or budget_hit
    return sel, tested, budget_hit


def reduce_to_stationary(E, sel, memo, stats, budget_2for1):
    """Alternate deletion and two-for-one until no further reduction."""
    sel = set(sel)
    rounds = 0
    while True:
        rounds += 1
        n0 = len(sel)
        sel = deletion_pass(E, sel, memo, stats)
        sel, _tested, _hit = two_for_one_pass(E, sel, memo, stats, budget_2for1)
        sel = deletion_pass(E, sel, memo, stats)
        if len(sel) == n0:
            break
        if rounds > 50:
            break
    return sel


# ---------------------------------------------------------------------------
# Depth optimisation (one-for-one) — used by B and after reductions
# ---------------------------------------------------------------------------
def one_for_one_depth(E, sel, memo, stats, budget, cur_md=None):
    """Accept one-for-one exchanges that strictly reduce doorway md (F1-F5 preserved).

    Performs COMPLETE passes over the full one-for-one neighbourhood (all a in S, all c not in S)
    using the fast md evaluator; a pass is 'complete' only if the budget was not reached. Accepts
    the single best improving move per pass, memoises evaluated map depths, and repeats until a
    complete pass finds no improvement (or the budget is exhausted).
    """
    sel = set(sel)
    cur = cur_md if cur_md is not None else E.md_doorway_fast(sel)
    cands = sorted(range(E.N), key=lambda c: -float(E.P.lines[c].length))
    md_cache = {}

    def mdof(t):
        key = frozenset(t)
        if key not in md_cache:
            md_cache[key] = E.md_doorway_fast(t)
        return md_cache[key]

    tested_total = 0
    accepted = []
    complete_all = True
    improved = True
    while improved and tested_total < budget:
        improved = False
        best = None  # (md, a, c)
        pass_complete = True
        for a in sorted(sel):
            for c in cands:
                if c in sel:
                    continue
                tested_total += 1
                stats["attempts"] += 1
                if tested_total >= budget:
                    pass_complete = False
                    break
                trial = (sel - {a}) | {c}
                if not E.fast_feasible(trial):
                    continue
                md = mdof(trial)
                if md < cur - 1e-12 and (best is None or md < best[0] - 1e-15):
                    best = (md, a, c)
            if tested_total >= budget:
                pass_complete = False
                break
        if not pass_complete:
            complete_all = False
            break
        if best is not None:
            md, a, c = best
            trial = (sel - {a}) | {c}
            if E.is_feasible(trial, memo):
                sel = trial; cur = md; improved = True
                accepted.append({"out": a, "in": c, "md": md})
                stats["accepted_one_for_one"] += 1
                stats["accepted"].append({"kind": "one_for_one", "out": [a], "in": [c],
                                          "md": md, "cardinality": len(sel)})
    stats["one_for_one_tested"] = stats.get("one_for_one_tested", 0) + tested_total
    stats["one_for_one_complete"] = complete_all
    return sel, accepted, cur


def new_stats():
    return {"attempts": 0, "trials_distinct": 0, "accepted": [],
            "accepted_deletions": 0, "accepted_two_for_one": 0,
            "accepted_one_for_one": 0, "accepted_three_for_two": 0,
            "two_for_one_tested": 0, "one_for_one_tested": 0}


def record(E, sel, label):
    cert = E.cert(sel)
    topo = E.topology(sel)
    return {"label": label, "selection": sorted(sel), "cardinality": len(sel),
            "certificate": cert, "topology": topo,
            "feasible": cert["feasible"],
            "measured_winding_rank": cert["measured_winding_rank"],
            "md_doorway": topo["md_doorway"], "md_internal": topo["md_internal"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--which", required=True)
    ap.add_argument("--budget", type=int, default=20000)
    args = ap.parse_args()
    log(f"start which={args.which} budget={args.budget}")
