"""Stage B — exhaustive one-for-one exchange search from the certified 28-line map.

Each exchange removes one selected line a and adds one unselected candidate c (28 lines).
Pipeline: coverage screen -> doorway screen -> exact fast rank (must be 24) -> full
independent certification. Records full rejection accounting and every certified solution.
Exhaustive over the 28 x 1506 one-for-one neighbourhood.
"""
import json
from experiments.kilo.landscape_ctx import Context, SEL28, EXP

OUT = EXP


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = Context()
    pool = ctx.pool
    sel = list(SEL28)
    sset = set(sel)
    # region coverage accounting: regions covered only by a single selected line
    from collections import defaultdict
    region_by = defaultdict(set)
    for i in sel:
        for k in ctx.cand_regions.get(i, set()):
            region_by[k].add(i)
    door_by = defaultdict(set)
    for i in sel:
        for o in ctx.cand_doors.get(i, set()):
            door_by[o].add(i)

    cands = [c for c in range(len(pool)) if c not in sset]
    n = 0
    rej_cov = rej_door = rej_rank = rej_conn = rej_clear = rej_full = 0
    feasible = []
    for a_local, a in enumerate(sel):
        keep = sset - {a}
        # regions/doors that become uncovered when a removed
        need_reg = {k for k, v in region_by.items() if v == {a}}
        need_door = {o for o, v in door_by.items() if v == {a}}
        for c in cands:
            n += 1
            if need_reg and not need_reg <= ctx.cand_regions.get(c, set()):
                rej_cov += 1; continue
            if need_door and not need_door <= ctx.cand_doors.get(c, set()):
                rej_door += 1; continue
            newset = keep | {c}
            if ctx.screen_rank(newset) != 24:
                rej_rank += 1; continue
            ok, why = ctx.certify(newset)
            if not ok:
                if why == "coverage": rej_cov += 1
                elif why == "doorway": rej_door += 1
                elif why == "connectivity": rej_conn += 1
                elif why == "clearance": rej_clear += 1
                else: rej_full += 1
                continue
            feasible.append({"removed": [a], "added": [c], "ids": sorted(newset)})
    # dedupe by canonical tuple
    seen = {}
    for f in feasible:
        seen[tuple(f["ids"])] = f
    distinct = sorted(seen.values(), key=lambda r: r["ids"])
    result = {
        "search": "one-for-one, EXHAUSTIVE over 28 x 1506",
        "exhaustive": True,
        "n_combinations": n,
        "rejected_coverage": rej_cov, "rejected_doorway": rej_door,
        "rejected_rank": rej_rank, "rejected_connectivity": rej_conn,
        "rejected_clearance": rej_clear, "rejected_full_other": rej_full,
        "n_feasible_exchanges": len(feasible),
        "n_distinct_feasible_maps": len(distinct),
        "distinct_feasible": distinct,
    }
    (OUT / "exchange-one-for-one.json").write_text(json.dumps(result, indent=1))
    print("1-for-1 combos", n, "feasible exchanges", len(feasible), "distinct maps", len(distinct))
    print("rej cov/door/rank/conn/clear/other:", rej_cov, rej_door, rej_rank, rej_conn, rej_clear, rej_full)
    for d in distinct[:10]:
        print("  distinct:", d["removed"], "->", d["added"])


if __name__ == "__main__":
    main()
