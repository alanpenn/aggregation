# Recovery Manifest – Pre-VS Code Update Checkpoint

| Field | Value |
| --- | --- |
| Backup date (UTC) | 2026-12-05T11:47Z |
| Project path | `/Users/ucft654/Developer/first-project/voronoi-app` |
| Git root | `/Users/ucft654/Developer/first-project` |
| Branch | `shortest-path-tangent-backbone` |
| Pre-checkpoint HEAD | `4e323579c45a1df1cc50e0ed3a8cced569aaf7a6` |
| GitHub remote | `https://github.com/alanpenn/aggregation.git` |
| iCloud base | `~/Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/` |

## Purpose
Verified recovery checkpoint of the Voronoi aggregation / space-syntax research
project before updating VS Code, covering angular-routing investigations, certification
runs, frozen axial benchmarks and configurational/dyad-scaling work.

## Protection model
- **Git-tracked**: source (`src/`, `app/`, `experiments/`, `tests/`), research
  handover docs (`*.md` in repo root), frozen benchmark data under
  `diagnostics/preserved-axial-benchmark/` and other tracked benchmark assets.
- **Git-ignored** (`voronoi-app/diagnostics/` is ignored): all diagnostic outputs,
  angular experiment results and figures. These are preserved via the iCloud
  snapshot and pre-existing `ResearchArchives/aggregation-data/`.
- **Not in Git, not committed** (would pollute history / large / machine-specific):
  `voronoi-app/.venv/`, `__pycache__/`, `.pytest_cache/`, `.kilo/` agent-manager
  state, the 9.2 MB `axial-785f65c7b42044b98f61076c11f93cc9.json` working copy of a
  preserved benchmark record (already mirrored in iCloud `aggregation-data/`), and
  `fontlist-v3.11.0.json` (font cache).

## Angular research directories (Git-ignored, preserved in iCloud snapshot)
- `diagnostics/strict-generalisation/angular-backbone-1/`
- `diagnostics/strict-generalisation/angular-backbone-validation-1/`
- `diagnostics/strict-generalisation/angular-full-access-certified-1/`
- `diagnostics/strict-generalisation/angular-exact-access-1/`
- `diagnostics/strict-generalisation/angular-doorway-1080-visualisation-1/`
- `diagnostics/strict-generalisation/angular-selection-optimisation-1/` — **absent locally; not created.**

## Restoring after a failed VS Code update
1. Reinstall / reopen VS Code pointed at `/Users/ucft654/Developer/first-project`.
2. In the workspace run `git fetch origin && git checkout shortest-path-tangent-backbone && git pull --ff-only origin shortest-path-tangent-backbone`.
3. Recreate the Python env: `cd voronoi-app && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
4. Restore ignored diagnostic/angular outputs from the newest iCloud snapshot:
   `ResearchArchives/voronoi-recovery-<DATE>/` (see snapshot manifest `SHA256SUMS`),
   or from `ResearchArchives/aggregation-data/` and
   `ResearchArchives/voronoi-research-handover-2026-11-24/`.
5. Verify with `.venv/bin/python -m pytest tests/test_flat40_configuration.py tests/test_flat40_dyad_scaling.py tests/test_syntax_colours.py tests/test_exact_axial.py`.

Do not run `git reset --hard`, `git clean`, or force-push during recovery.
