import sys, os
ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT); sys.path.insert(0, ROOT)
sys.path.insert(0, "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts")
sys.path.insert(0, "diagnostics/strict-generalisation/canonical-multiseed-30-1/scripts")
import ms_batch as MB
for t, s in [("hill", 7), ("hill", 101), ("ridge", 42), ("shoulder", 101), ("twin_peaks", 101)]:
    r = MB.replay(t, s)
    ok = all(v["replay_feasible"] and v["fingerprints_match"] for v in r.values())
    print(f"{t}-{s}:", "OK" if ok else "FAIL", flush=True)
