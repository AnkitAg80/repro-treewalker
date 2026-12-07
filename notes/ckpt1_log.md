# Checkpoint 1 Running Log — TreeWalker (`arXiv:2610.03939`)

Builder: `antigravity` (`t1v`)  
Repo: `Shopify/treewalker` @ tag `neurips2026-final` (`e7fdd9c6c422b91c80c64fdb4d02f1ed04abdb83`)  
Date: 2026-12-07

---

## 1. Environment & Repo Inspection
- Read `lanes/COMMON.md`, `lanes/TREEWALKER.md`, `paper_debate/FINAL_PICKS.md`, `paper_debate/debate/round2_*.md`, and claim card `2610.03939` from `paper_debate/claims_data/claims.jsonl`.
- Confirmed `repos/treewalker` is clean on branch `main` at `e7fdd9c` (`neurips2026-final`) with Git LFS files pulled (`1.6 GB`), including `experiments/data/runs/scenario-v1-{x86_64,retime-r8-x86_64,aarch64}` and `camera-ready-{x86_64,aarch64}`.
- Inspected WSL2 Ubuntu (`Ubuntu 26.04 LTS`, kernel `6.18.58.1-microsoft-standard-WSL2`):
  - CPU (`lscpu`): `12th Gen Intel(R) Core(TM) i7-12700H`, x86_64, 20 logical CPUs (10 cores × 2 threads, family 6, model 154, stepping 3), AVX2 / AVX_VNNI, L1d 480 KiB, L1i 320 KiB, L2 12.5 MiB, L3 24 MiB.
  - Memory: `7.6 GiB` RAM + `2.0 GiB` swap inside WSL; `954 GB` free disk in `/home/ankit`.
  - Initially missing inside WSL: `build-essential` (`gcc`/`g++`/`libc6-dev`), `pkg-config`, `cmake`, `rustup`/`cargo`, `uv`. `python3` (3.14.4), `git`, `rsync`, `taskset`, `curl` were present.

## 2. WSL Setup & Repo Sync
1. Installed system packages in WSL Ubuntu:
   - Command: `wsl -d Ubuntu -u root -- bash -c 'export DEBIAN_FRONTEND=noninteractive; apt-get update -qq && apt-get install -y -qq build-essential pkg-config libgomp1 cmake'`
   - Result: Exit 0 (1m04s). Installed `gcc-15` (15.2.0), `g++-15`, `cmake` (4.2.3), `libc6-dev`, `libgomp1`, `pkg-config`.
2. Synced repository into WSL home:
   - Command: `rsync -a /mnt/c/Users/ankit/Downloads/neurips/repos/treewalker/ "$HOME/treewalker/"`
   - Result: Exit 0 (1m08s), `1.6G` in `/home/ankit/treewalker`.
3. Installed `rustup` (`--default-toolchain none`, so `rust-toolchain.toml` governs) and `uv 0.13.13`:
   - Command: `curl --proto "=https" --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain none && curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Result: Exit 0 (25s).

## 3. Build, Library Tests & Author-Table Reproduction Attempt
1. Installed exact Rust toolchain from `rust-toolchain.toml` (`rustc 1.97.1 (8bab26f4f 2026-07-14)`) and ran library release tests:
   - Command: `cargo test --release`
   - Result: Exit 0 (3m04s including toolchain download + compile). **62/62 passed** (25 unit tests, 14 `tests/import.rs` including `without_exact_sums_production_is_the_full_walk_bit_for_bit`, 9 `tests/predictor.rs`, 8 `tests/research.rs`, 6 doc-tests).
2. Synced Python 3.14 environment and attempted full `tables` + `numbers` concurrently with `sweep_bench` build:
   - Command A: `uv sync --locked && uv run treewalker-exp tables && uv run treewalker-exp numbers`
   - Command B: `RUSTFLAGS="-C target-cpu=native" cargo build --manifest-path experiments/benchmarks/Cargo.toml --target-dir target --release --bin sweep_bench --features external-bench,pmu`
   - **Failure / OOM recorded**: `uv sync --locked` succeeded (53 packages in 53s), and `treewalker-exp tables` wrote `decomposition_table.tex` and `ablation_effects.md`, then hit WSL's 7.6 GiB RAM limit (`6.5 GiB` RSS + `1.0 GiB` swap while Polars loaded the full 712-cell `camera-ready-{x86_64,aarch64}` Parquet tables concurrently with `rustc`'s fat-LTO link) and exited with code 1 after 11m42s.
   - `sweep_bench` finished compiling cleanly (`Finished release profile [optimized] target(s) in 7m 56s`).
3. Checked committed author `scenario-v1` runs:
   - Command: `uv run treewalker-exp check-run experiments/data/runs/scenario-v1-x86_64 experiments/data/runs/scenario-v1-aarch64`
   - Result: Exit 0 (`gates: all pass`; both 16-cell runs have `exact_sums = False`, schema 6, all methods validated).

## 4. Dataset Fetching Failure & Opt-in Parquet Fallback
1. Attempted default `credit` dataset fetch:
   - Command: `uv run treewalker-exp fetch credit`
   - **Failure recorded**: `requests.exceptions.HTTPError: 404 Client Error: Not Found for url: https://openml.org/datasets/0004/42477/dataset_42477.arff` (redirected from `https://openml.org/data/v1/download/21854402/default-of-credit-card-clients.arff`).
2. Queried OpenML metadata (`https://www.openml.org/api/v1/json/data/42477`) and probed mirror endpoints:
   - Legacy ARFF URLs (`/data/download/21854402/...`, `api.openml.org/...`) returned HTTP 404; `openml1.win.tue.nl` failed TLS trust.
   - Official OpenML Parquet URL `https://openml.org/datasets/0004/42477/dataset_42477.pq` returned HTTP 200 (`1,825,587` bytes, SHA-256 `07d788ff41012cdf03d6b9d7471aaf4d446431f3a0aa960f5ddcda97c9fa37c0`, shape `(30000, 25)`, exact columns `id, x1..x23, y`).
   - Also verified `uv run treewalker-exp fetch support flchain` succeeded with pinned SHA-256s.
3. Added opt-in Parquet mirror fallback in `experiments/treewalker_exp/datasets.py` gated behind `TREEWALKER_CREDIT_SOURCE=parquet` (default preserves the original ARFF code path unchanged). Verified `ruff check` and `mypy` passed cleanly.

## 5. Preparing `scenario-v1` & Correctness Checks
1. First `prepare` attempt:
   - Command: `TREEWALKER_CREDIT_SOURCE=parquet uv run treewalker-exp prepare --suite scenario-v1 --validate`
   - **Failure / stall recorded**: LightGBM training on 24,000 rows stalled for >5 min at `1832% CPU` (classic `libgomp` active spin-wait contention across 20 hybrid Alder Lake threads under WSL2). Killed process.
2. Re-ran with `OMP_WAIT_POLICY=PASSIVE OMP_NUM_THREADS=8`:
   - Command: `OMP_WAIT_POLICY=PASSIVE OMP_NUM_THREADS=8 TREEWALKER_CREDIT_SOURCE=parquet uv run treewalker-exp prepare --suite scenario-v1 --validate`
   - Result: Exit 0 (6m36s including `treewalker-bench` incremental compile + validation). All 16 cells `ready` and all **16/16 `VALIDATE PASS`** (2,000 groups each).
3. Verified generated file SHA-256s against authors' committed `scenario-v1-x86_64/cells.json`:
   - Result: **128/144 EXACT SHA-256 MATCHES** across all 16 cells (`model_native.txt`, `model_treelite.bin`, `oracle.bin`, `predictions.npy`, `reference.bin`, `entities.npy`, `group_offsets.bin`, `walker_config.json` all matched bit-for-bit).
   - Only `test_data.bin` (16/144) differed in hash due to 1-ULP `libm` differences in `np.power(2.0, rng.uniform(-1, 1))` (`workloads.py:191`) across host libc/SIMD implementations; every prediction, oracle output, and tree-walk counter remained 100% identical.
4. Ran `preflight`:
   - Command: `uv run treewalker-exp preflight --suite scenario-v1`
   - **Expected failure recorded**: `hardware counters: no event table for Intel family Some(6) model Some(154) (mapped: family 6, models 0xCF, 0xAD)` — `sweep_bench` only maps Xeon Emerald/Granite Rapids PMU tables, so local runs pass `--set hardware_counters=false --set sentinel_every=0`.
5. Ran full `treewalker-bench` artifact correctness test suite:
   - Command: `cargo test --manifest-path experiments/benchmarks/Cargo.toml --target-dir target --release --features research`
   - Result: Exit 0 (9m24s including build). **64/64 passed** (45 unit tests, 1 `config_test`, 10 `correctness.rs` tests including `every_check_on_every_cell` and `scenario_credit_json_matches_binary`, 8 `parse_test`).

## 6. Benchmarking `scenario-v1` (Core-Pinned x86_64)
1. Camera-ready protocol (`exact_sums=false`, `min_rounds=4`, `taskset -c 0`):
   - Command: `uv run treewalker-exp run --suite scenario-v1 --run-id scenario-v1-repro-x86_64 --core 0 --set exact_sums=false --set hardware_counters=false --set sentinel_every=0`
   - Result: Exit 0 (**3m40.9s** wall time for all 16 cells, 646,656 sample rows).
   - Packed (`pack --remove`): 2.6 MB total (`samples.parquet` 1.7 MB, `counters.parquet` 0.5 MB, `stages.parquet` 0.2 MB).
   - `check-run`: Exit 0 (**`gates: all pass`**; all 16 cells validated, `exact_sums = False`).
2. Library-default comparison (`exact_sums=true`, `min_rounds=4`, `taskset -c 0`):
   - Command: `uv run treewalker-exp run --suite scenario-v1 --run-id scenario-v1-exact-x86_64 --core 0 --set exact_sums=true --set hardware_counters=false --set sentinel_every=0`
   - Result: Exit 0 (**3m52.3s** wall time for all 16 cells, 756,416 sample rows).
   - Packed (`pack --remove`): 2.9 MB total.
   - `check-run --exact-sums on`: Exit 0 (**`gates: all pass`**; all 16 cells validated, `exact_sums = True`).

## 7. Verification, Comparison & Arm64 Workflow
1. Created `scripts/verify_scenario_v1.py` (fixed 4 initial `ruff` style/import lint warnings on first run, then `ruff check` passed with 0 issues).
2. Ran verification against authors' committed `scenario-v1-{x86_64,retime-r8-x86_64,aarch64}`:
   - Exact counter identity: **0 diffs** between `author_x86` and `author_arm`; **0 diffs** between `local_f64` and `author_x86` across all 16 cells × 2 variants × all counter columns.
   - Reproduced `notes/scenario_credit_intel_author.md` and `notes/scenario_credit_arm_author.md` directly via `treewalker_exp.tables.scenario_table`, matching the claim card's Table 10 numbers verbatim (`15.15/12.82/10.32/8.12×` Intel; `9.21/8.38/7.37/6.22×` Arm at `G=128`).
   - Exported compact summaries `notes/local_x86_64_scenario_v1_comparison.{csv,json}` and copied raw packed runs to `experiments/data/runs/scenario-v1-{repro,exact}-x86_64/` (gitignored).
3. Drafted `.github/workflows/arm64-bench.yml` targeting `ubuntu-24.04-arm` (`workflow_dispatch`, full 16-cell `scenario-v1` + optional `exact_sums=true` + artifact upload; not pushed).
4. Ran Python test suite `uv run pytest -q`: **292/292 passed** (32.35s).

## 8. Moderator (`t1r`) Review Fixes
- Updated `.github/workflows/arm64-bench.yml`: set `lfs: false` (our fork `AnkitAg80/repro-treewalker` skips pushing the 1.6 GB LFS data), replaced the author-comparison step with `treewalker-exp summarize` + `scripts/verify_scenario_v1.py --no-author` so zero workflow steps touch committed `experiments/data/runs/*.parquet`, and documented running full author-data comparison offline after downloading the artifact.
- Added `--no-author` mode to `scripts/verify_scenario_v1.py` and verified it passes with `--runs-dir /tmp/nonexistent-runs` (proving zero reads of committed LFS files) as well as `ruff check`.
- Updated `notes/ckpt1_report.md` and `readme_ckpt1.md` to explicitly name `test_data.bin` (across all 16 cells) as the 16/144 files differing in SHA-256 and note that local `k=1`/`k=2` `G=128` speedups sitting above the authors' Intel Xeon 95% CIs are consistent with the claim on a different CPU.
