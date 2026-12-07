# Checkpoint 2 Running Log — TreeWalker (`arXiv:2610.03939`)

Builder: `antigravity` (`t1v`)  
Date: 2026-12-07

## 1. GitHub Actions Arm64 Run (`47843518044`, `ubuntu-24.04-arm`)
- Moderator `t1r` pushed the repo without LFS and triggered `.github/workflows/arm64-bench.yml` on `ubuntu-24.04-arm` (run `47843518044`, commit `82f20e25f28063d3c32a175414513f59441e1b63`), then downloaded and unzipped the `treewalker-scenario-v1-arm64` artifact to `notes/arm64_artifact/`.
- Inspected `notes/arm64_artifact/arm64-results/arm64-host-info.txt` and `scenario-v1-repro-aarch64/run.json`:
  - Host: `ARM Neoverse-N2` (Azure Cobalt 100, `0x41`/`0xd49`, 4 physical cores, `smt_active = 0`, 128 MiB L3, Ubuntu 24.04.2 LTS, kernel `7.0.0-1020-azure`, 15 GiB RAM).
  - Timer: `cntvct_el0` at `1.000 GHz` (`cntfrq_el0`, `0.0%` relative difference, read-pair p50/p90/p99 = `24 ticks`).
  - Wall times: `scenario-v1-repro-aarch64` (`exact_sums=false`) completed all 16 cells in **59s** (51.6 MB peak RSS); `scenario-v1-exact-aarch64` (`exact_sums=true`) completed all 16 cells in **58s** (51.4 MB peak RSS).

## 2. Offline Verification (WSL Ubuntu against Committed LFS Runs)
1. Synced downloaded packed Arm64 runs into WSL `/home/ankit/treewalker/experiments/data/runs/`.
2. Ran `uv run treewalker-exp check-run experiments/data/runs/scenario-v1-repro-aarch64`:
   - Result: Exit 0 (**`gates: all pass`**, all 16 cells validated, `exact_sums = False`).
3. Ran `uv run treewalker-exp check-run --exact-sums on experiments/data/runs/scenario-v1-exact-aarch64`:
   - Result: Exit 0 (**`gates: all pass`**, all 16 cells validated, `exact_sums = True`).
4. Ran `uv run python scripts/verify_scenario_v1.py --local-run experiments/data/runs/scenario-v1-repro-aarch64 --exact-run experiments/data/runs/scenario-v1-exact-aarch64 --local-label arm64_gha --local-arch arm --out-dir notes`:
   - Result: Exit 0, verdict `SUPPORTED`, 16/16 cells > 1×, monotonic in `G`, `G=128` speedups `12.05× / 10.83× / 9.30× / 7.45×` (`k=1/2/4/8`, min `7.45×` vs `2×` falsification bar).
   - Exported compact summaries `notes/arm64_gha_scenario_v1_comparison.{csv,json}`.
5. Ran 4-way exact integer work-counter identity check across all 15 integer columns of `counters.parquet` (`exact_sums=false`, 16 cells × 2 variants):
   - `arm64_gha` vs `author_aarch64`: **EXACT MATCH (`0` diffs)**
   - `arm64_gha` vs `author_x86_64`: **EXACT MATCH (`0` diffs)**
   - `arm64_gha` vs `local_x86_64`: **EXACT MATCH (`0` diffs)**
6. Checked `scenario-v1-repro-aarch64/cells.json` file SHA-256s vs `scenario-v1-aarch64/cells.json`:
   - **128/144 exact matches**; only `test_data.bin` (16 cells) differed due to 1-ULP `libm` in `np.power(2.0, ...)`.

## 3. Deliverables & Cleanup
- Added `notes/arm64_artifact/` to `.gitignore` so raw Arm64 Parquet files remain local and uncommitted.
- Fixed the console column header in `scripts/verify_scenario_v1.py` (`Local TW (us)` instead of hardcoded `Local x86 TW (us)`).
- Wrote `notes/ckpt2_report.md` and `notes/ckpt2_log.md`, committed compact summaries and reports locally on `main`, and reported verdict to `t1r`.
