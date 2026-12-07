# Checkpoint 1 Report — TreeWalker (`arXiv:2610.03939`)

**Verdict (Checkpoint 1, x86_64 + committed x86_64/Arm64 cross-check): SUPPORTED**  
All 16/16 `(k, G)` credit-scenario cells (`scenario-v1`, Table 3 & Table 10) run cleanly from scratch, pass every validity and correctness gate, match the authors' deterministic work counters with **0 integer differences** across all 16 cells and both evaluators, and clear every falsification bar by a wide margin.

---

## 1. Host & Build Environment

| Property | Value |
|---|---|
| Host OS / Kernel | WSL2 Ubuntu 26.04 LTS (`6.18.58.1-microsoft-standard-WSL2`) |
| CPU (`lscpu`) | `12th Gen Intel(R) Core(TM) i7-12700H` (x86_64, 10C/20T, family 6, model 154, AVX2/AVX_VNNI, 24 MiB L3) |
| Pinning | `taskset -c 0` (single P-core), fresh process per cell (`fresh_process = true`) |
| Memory (WSL) | 7.6 GiB RAM + 2.0 GiB swap |
| Rust toolchain | `rustc 1.97.1 (8bab26f4f 2026-07-14)` (`-C target-cpu=native`, LTO fat, pinned by `rust-toolchain.toml`) |
| Python / C++ | CPython `3.14.4` (`uv 0.13.13`, `uv.lock`), `gcc-15` (`15.2.0`), `cmake 4.2.3` |
| Repo pin | `Shopify/treewalker` @ tag `neurips2026-final` (`e7fdd9c`) |

## 2. What Works (Verified by Execution)

- **Library tests (`cargo test --release`)**: **62/62 passed** (25 unit, 14 import including bit-for-bit `without_exact_sums_production_is_the_full_walk_bit_for_bit`, 9 predictor, 8 research, 6 doc-tests).
- **Benchmark & artifact correctness tests (`cargo test -p treewalker-bench --release --features research`)**: **64/64 passed** (45 unit, 1 config, 10 artifact correctness including `every_check_on_every_cell` and `scenario_credit_json_matches_binary`, 8 parser tests).
- **Python suite (`uv run pytest -q`)**: **292/292 passed**; `ruff check` and `mypy` clean on all edits.
- **Data & model identity**: Re-training `scenario_credit` (LightGBM `T=500, L=8`) and generating all 16 `whatif-v1` cells matched **128/144 file SHA-256s** bit-for-bit against `experiments/data/runs/scenario-v1-x86_64/cells.json` (`model_native.txt`, `model_treelite.bin`, `oracle.bin`, `predictions.npy`, `reference.bin`, `entities.npy`, `group_offsets.bin`, `walker_config.json` × 16 cells), and passed **16/16 `sweep_bench validate`** (2,000 groups each). The **16/144 files that differed in SHA-256 are `test_data.bin` across all 16 cells** (caused by 1-ULP `libm`/SIMD differences in `np.power(2.0, rng.uniform(-1, 1))` in `workloads.py:191`; every prediction, stage oracle, and deterministic tree-walk counter remained 100% bit-for-bit identical).
- **Committed author table reproduction**: `treewalker_exp.tables.scenario_table` reproduces the claim card's exact Table 10 numbers (`15.15 / 12.82 / 10.32 / 8.12×` Intel; `9.21 / 8.38 / 7.37 / 6.22×` Arm at `G=128`) and `decomposition_table.tex` (Table 1).
- **Full 16-cell `scenario-v1` x86_64 runs**: Both `exact_sums=false` (camera-ready paper protocol) and `exact_sums=true` (v2/v3 library default) completed all 16 cells and passed `treewalker-exp check-run` (`gates: all pass`). Raw packed Parquet runs saved locally (gitignored) and compact CSV/JSON summaries committed in `notes/local_x86_64_scenario_v1_comparison.{csv,json}`.
- **Arm64 CI workflow**: `.github/workflows/arm64-bench.yml` drafted for `ubuntu-24.04-arm` (`lfs: false`, zero reads of committed LFS Parquet files; offline author-data comparison performed after downloading the workflow artifact; not pushed).

---

## 3. Full 16-Cell Results & Work-Ratio Audit (`exact_sums = false`)

Comparison of our local i7-12700H WSL2 run (`scenario-v1-repro-x86_64`) against the authors' committed Intel Xeon Platinum 8581C (`scenario-v1-x86_64` + `scenario-v1-retime-r8-x86_64`) and Google Axion Neoverse V2 (`scenario-v1-aarch64`) runs using the authors' exact nested-median estimand and 1,000-rep crossed-cluster paired bootstrap (`scripts/verify_scenario_v1.py`):

| k | G | Local x86 TW (µs) | Local x86 FW (µs) | Local x86 Speedup [95% CI] | Author Intel | Author Arm | Precompute W/(GTL) | Trace W/(GTL) | Pred (d_v+1)/L | d_v | Trace Dev% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 44.64 | 92.16 | **2.06×** [2.03, 2.10] | 1.96× | 1.77× | 0.351 | 0.413 | 0.188 | 0.50 | +119.98% |
| 1 | 16 | 55.60 | 303.22 | **5.45×** [5.37, 5.54] | 5.16× | 4.46× | 0.183 | 0.245 | 0.188 | 0.50 | +30.68% |
| 1 | 64 | 77.05 | 924.74 | **12.00×** [11.64, 12.54] | 11.79× | 7.74× | 0.140 | 0.202 | 0.188 | 0.50 | +7.75% |
| 1 | 128 | 95.13 | 1614.82 | **16.98×** [16.60, 17.21] | **15.15×** | **9.21×** | 0.133 | 0.195 | 0.188 | 0.50 | **+3.89%** |
| 2 | 4 | 44.80 | 71.71 | **1.60×** [1.59, 1.63] | 1.60× | 1.47× | 0.359 | 0.502 | 0.268 | 1.15 | +87.11% |
| 2 | 16 | 64.86 | 266.17 | **4.10×** [4.04, 4.29] | 4.16× | 3.72× | 0.186 | 0.329 | 0.268 | 1.15 | +22.61% |
| 2 | 64 | 114.72 | 1174.07 | **10.23×** [10.09, 10.37] | 10.00× | 6.90× | 0.141 | 0.284 | 0.268 | 1.15 | +5.75% |
| 2 | 128 | 165.33 | 2321.77 | **14.04×** [13.79, 14.20] | **12.82×** | **8.38×** | 0.133 | 0.276 | 0.268 | 1.15 | **+2.88%** |
| 4 | 4 | 81.96 | 102.12 | **1.25×** [1.23, 1.26] | 1.29× | 1.21× | 0.375 | 0.635 | 0.386 | 2.09 | +64.61% |
| 4 | 16 | 111.35 | 352.48 | **3.17×** [3.13, 3.21] | 3.21× | 2.93× | 0.193 | 0.453 | 0.386 | 2.09 | +17.44% |
| 4 | 64 | 132.59 | 1052.32 | **7.94×** [7.63, 8.14] | 8.01× | 5.97× | 0.143 | 0.403 | 0.386 | 2.09 | +4.50% |
| 4 | 128 | 161.24 | 1720.41 | **10.67×** [10.51, 10.81] | **10.32×** | **7.37×** | 0.135 | 0.395 | 0.386 | 2.09 | **+2.27%** |
| 8 | 4 | 70.09 | 72.35 | **1.03×** [1.02, 1.05] | 1.08× | 1.04× | 0.401 | 0.875 | 0.601 | 3.81 | +45.55% |
| 8 | 16 | 103.19 | 258.92 | **2.51×** [2.47, 2.55] | 2.57× | 2.40× | 0.205 | 0.679 | 0.601 | 3.81 | +13.01% |
| 8 | 64 | 146.12 | 874.36 | **5.98×** [5.91, 6.13] | 6.17× | 4.97× | 0.148 | 0.622 | 0.601 | 3.81 | +3.49% |
| 8 | 128 | 238.56 | 1911.13 | **8.01×** [7.83, 8.17] | **8.12×** | **6.22×** | 0.138 | 0.611 | 0.601 | 3.81 | **+1.78%** |

### Claim-Card Falsification Checks
1. **Deterministic work-counter identity**: **0 integer differences** across all 16 cells × 2 variants (`all-on`, `disable_varying_precompute`) between our local run, `scenario-v1-x86_64`, and `scenario-v1-aarch64`.
2. **Trace work ratio at `G=128` vs `(d_v+1)/L` (`L=8`)**: `+1.78%` to `+3.89%` (`k=8..1`), matching the paper's `d_v = 0.50 / 1.15 / 2.09 / 3.81` and reported ~1.7–3.7% bound (identical to authors' Parquet data). Precompute work ratio converges smoothly toward `1/L = 0.125` (`0.133–0.138` at `G=128`).
3. **Speedup > 1× in all 16 cells (and all `G ≥ 16`)**: **PASS** (16/16 cells > 1.0×; `G ≥ 16` ranges from `2.51×` to `16.98×`).
4. **Monotonically rising with `G` for every `k`**: **PASS** for all `k ∈ {1, 2, 4, 8}`.
5. **Falsification bar (`< 2×` at `G=128` for any `k`)**: **PASS** (minimum at `G=128` is **8.01×** at `k=8`, 4× above the falsification threshold).
6. **Comparison to authors' Intel 95% CIs at `G=128`**: Our local `k=1` (`16.98× [16.60, 17.21]` vs authors' `15.15× [15.07, 15.31]`) and `k=2` (`14.04× [13.79, 14.20]` vs authors' `12.82× [12.71, 12.89]`) speedups lie **above** the authors' Xeon 8581C confidence intervals (`k=4` and `k=8` overlap or sit right beside them). Because the claim asserts substantial speedup over full walk rather than an exact hardware-independent latency ratio, achieving *higher* speedups on a different CPU microarchitecture/cache hierarchy (Alder Lake i7-12700H vs Emerald Rapids Xeon 8581C) is **consistent with the claim, not a contradiction**.

### Bonus Audit: `exact_sums = true` (v2/v3 default) vs `exact_sums = false` (camera-ready)
At `G=128`, enabling `exact_sums = true` replaces per-row `f64` leaf adds with fixed-point group-level accumulation (cutting `leaf_adds` at `k=1, G=128` from `128,000,000` to `10,860,956`), yielding speedups of **22.74× / 14.74× / 9.35× / 6.24×** (`k=1/2/4/8`) on local x86_64 — faster at low `k` (`k=1,2`) and slower at `k=8` (`440.6 µs` vs `238.6 µs`), confirming why pinning tag `neurips2026-final` with `exact_sums = false` is required to reproduce Table 10 cleanly.

---

## 4. Measured Throughput & Resource Estimate

- **GPU requirement**: **0.0 T4-hours** (CPU-only lane).
- **Measured local x86_64 runtime** (WSL2, i7-12700H):
  - First-time Rust + `sweep_bench` release/LTO build: ~10 min (`cargo test --release` 2m + `sweep_bench` 8m).
  - `prepare --suite scenario-v1 --validate`: ~3.5 min (excluding rebuild).
  - Full 16-cell `scenario-v1` benchmark (`exact_sums=false`, 4–10 rounds): **3m41s** (`0.06 CPU-h`).
  - Full 16-cell `scenario-v1` benchmark (`exact_sums=true`, 4–10 rounds): **3m52s** (`0.06 CPU-h`).
- **Estimated Checkpoint 2 compute**:
  - GitHub Actions `ubuntu-24.04-arm` (4 vCPU Arm64): ~10–15 min cold build + ~4–6 min benchmark (`exact_sums=false` + `exact_sums=true`) = **~0.35 CPU-h wall time** (**0 T4-h**).
  - Optional Kaggle x86_64 CPU run (cleaner server Xeon than laptop turbo): **~0.25 CPU-h** (**0 T4-h**).

---

## 5. Deviations from Paper / Author Code

1. **OpenML 42477 Parquet mirror (`TREEWALKER_CREDIT_SOURCE=parquet`)**: The authors' pinned ARFF URL (`https://openml.org/data/v1/download/21854402/default-of-credit-card-clients.arff`) now redirects to HTTP 404. We added an opt-in fallback to OpenML's official Parquet mirror (`https://openml.org/datasets/0004/42477/dataset_42477.pq`, pinned SHA-256 `07d788ff...`) behind env var `TREEWALKER_CREDIT_SOURCE=parquet`; the default code path remains untouched. Verified **128/144 exact file hash matches** (including identical trained model and oracle) and **0 counter differences**.
2. **`--set hardware_counters=false --set sentinel_every=0`**: `sweep_bench` only defines PMU event tables for Xeon Emerald/Granite Rapids (`0xCF`, `0xAD`), not Alder Lake (`0x9A`), and WSL2 does not expose raw PMU counters. Disabling sentinel avoids compiling C baselines (`tl2cgen`/`lleaves`) for SUPPORT just to time a sentinel on a `methods = "treewalker"` suite.
3. **`OMP_WAIT_POLICY=PASSIVE OMP_NUM_THREADS=8` during `prepare`**: Needed in WSL2 on 20-thread hybrid Alder Lake to avoid a `libgomp` OpenMP spin-wait stall in LightGBM training; produces the exact bit-for-bit identical `model_native.txt` SHA-256 (`deb0c25ad70c7b54...`).
4. **Unpinned laptop DVFS/turbo**: Unlike GCE's locked `ALL_CORE_MAX` turbo + SMT off + ASLR off, laptop turbo fluctuates across per-cell processes (visible in absolute µs across cells), though the paired A-B-B-A protocol cancels frequency drift cleanly inside each cell (95% CI half-widths ~1–2.5%).
5. **`test_data.bin` 1-ULP `libm` difference**: `np.power(2.0, rng.uniform(-1, 1))` differs by 1 ULP across host `libm`/SIMD, changing `test_data.bin`'s SHA-256 while leaving all predictions, stage oracles, and work counters 100% bit-for-bit identical.

---

## 6. Open Risks & Checkpoint 2 Launch Plan

### Open Risks
- **Arm64 runner noise**: GitHub Actions `ubuntu-24.04-arm` is a shared virtualized Arm runner without locked turbo or SMT control; absolute latency variance may be higher, so paired A-B-B-A speedups and exact work counters remain the primary verdict anchors.
- **Full `tables`/`numbers` RAM footprint**: Regenerating all 712-cell camera-ready tables (`treewalker-exp tables`) peaks at ~7–8 GB RAM and OOMs on 7.6 GiB WSL if run alongside a Rust build. Running `scenario-v1` analysis alone via `scripts/verify_scenario_v1.py` uses <200 MB RAM.
- **Upstream OpenML ARFF 404**: Any clean reproduction without our `TREEWALKER_CREDIT_SOURCE=parquet` opt-in fails to fetch `credit`.

### Checkpoint 2 Launch Plan
1. Push branch to our `origin` fork (`AnkitAg80/repro-treewalker`) and trigger `.github/workflows/arm64-bench.yml` via `workflow_dispatch` on `ubuntu-24.04-arm` to obtain independent Arm64 measurements across all 16 `(k, G)` cells (both `exact_sums=false` and `exact_sums=true`).
2. Download the uploaded `treewalker-scenario-v1-arm64` artifact, verify 0 integer counter diffs on Arm64, and merge x86_64 + Arm64 + Author Intel + Author Arm into the final Open Artifact dataset card and portable CLI/Docker reproduction kit.
3. Optionally run one clean x86_64 pass on a Kaggle CPU runner (Xeon) to confirm tighter absolute latency stability alongside the laptop WSL2 run.
