"""Stage B (cont.) — bounded prioritised two-for-two exchange search.

Two-for-two keeps 28 lines. Prioritised scope (documented, NOT exhaustive):
  * removed pairs: pairs drawn from the 26 lines that admit a feasible one-for-one swap
    (the 'flexible' set), because those lines are demonstrably exchangeable without
    breaking the network; plus the base itself.
  * added pairs: candidates drawn from those that individually appear in at least one
    feasible one-for-one solution (the 200 discovered 1-for-1 additions), plus the
    all-24-hole pool. This targets additions already shown compatible with the network.

Pipeline: coverage screen -> doorway screen -> exact fast rank (24) -> full certification.
Dedupe by canonical id tuple (against base and all discovered maps). Checkpointed.
"""
import json
import itertools
from experiments.kilo.landscape_ctx import Context, SEL28, EXP

OUT = EXP


def main():
    import os
    max_comb = int(os.environ.get("MAX_COMB", "0"))
    ctx = Context()
    d1 = json.load(open(OUT / "exchange-one-for-one.json"))
    flexible = sorted({m["removed"][0] for m in d1["distinct_feasible"]})
    added_seen = sorted({m["added"][0] for m in d1["distinct_feasible"]})
    base = set(SEL28)
    sset = set(SEL28)
    from collections import defaultdict
    region_by = defaultdict(set)
    for i in SEL28:
        for k in ctx.cand_regions.get(i, set()):
            region_by[k].add(i)
    door_by = defaultdict(set)
    for i in SEL28:
        for o in ctx.cand_doors.get(i, set()):
            door_by[o].add(i)

    # added pool: 1-for-1 additions + top all-hole candidates (bounded to keep search finite)
    added_pool = sorted(set(added_seen))
    print("flexible removed lines", len(flexible), "added pool", len(added_pool), flush=True)
    removed_pairs = list(itertools.combinations(flexible, 2))
    added_pairs = list(itertools.combinations(added_pool, 2))
    n_theory = len(removed_pairs) * len(added_pairs)
    print("theoretical scope", len(removed_pairs), "x", len(added_pairs), "=", n_theory, flush=True)

    known = {tuple(SEL28)} | {tuple(m["ids"]) for m in d1["distinct_feasible"]}
    n = 0
    rej_cov = rej_door = rej_rank = rej_full = 0
    new_maps = []
    for (a, b) in removed_pairs:
        keep = sset - {a, b}
        need_reg = {k for k, v in region_by.items() if v <= {a, b}}
        need_door = {o for o, v in door_by.items() if v <= {a, b}}
        for (c, dd) in added_pairs:
            n += 1
            if c in keep or dd in keep or c == dd:
                continue
            if need_reg and not need_reg <= (ctx.cand_regions.get(c, set()) | ctx.cand_regions.get(dd, set())):
                rej_cov += 1; continue
            if need_door and not need_door <= (ctx.cand_doors.get(c, set()) | ctx.cand_doors.get(dd, set())):
                rej_door += 1; continue
            newset = keep | {c, dd}
            canon = tuple(sorted(newset))
            if ctx.screen_rank(newset) != 24:
                rej_rank += 1; continue
            ok, why = ctx.certify(newset)
            if not ok:
                rej_full += 1; continue
            if canon in known:
                continue
            known.add(canon)
            new_maps.append({"removed": [a, b], "added": [c, dd], "ids": list(canon)})
        if n % 20000 < len(added_pairs):
            json.dump({"n_comb": n, "rej_cov": rej_cov, "rej_door": rej_door, "rej_rank": rej_rank,
                       "rej_full": rej_full, "new_maps_count": len(new_maps),
                       "new_maps": new_maps},
                      open(OUT / "exchange-two-for-two-checkpoint.json", "w"), indent=1)
            print("checkpoint n", n, "new", len(new_maps), flush=True)
        if max_comb and n >= max_comb:
            print("reached MAX_COMB", max_comb, flush=True)
            break
    else:
        max_comb = None  # completed fully
    result = {
        "search": "two-for-two, BOUNDED (removed pairs from flexible lines; added pairs from 1-for-1 additions)",
        "exhaustive": max_comb is None,
        "theoretical_scope": n_theory, "tested": n,
        "stopping": "completed" if max_comb is None else f"bounded cutoff at {max_comb}",
        "rejected_coverage": rej_cov, "rejected_doorway": rej_door,
        "rejected_rank": rej_rank, "rejected_full": rej_full,
        "n_new_distinct_maps": len(new_maps), "new_maps": new_maps,
    }
    (OUT / "exchange-two-for-two.json").write_text(json.dumps(result, indent=1))
    print("2-for-2 tested", n, "new distinct", len(new_maps))


if __name__ == "__main__":
    main()
