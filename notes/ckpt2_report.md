# Checkpoint 2 Report — TreeWalker (`arXiv:2610.03939`)

**Final Verdict (Independent x86_64 + Independent Arm64 + Author Intel & Arm Cross-Check): SUPPORTED**  
TreeWalker's Table 10 credit-scenario claim (`scenario-v1`, LightGBM `T=500, L=8`, all 16 `(k, G)` cells) is **independently reproduced on both x86_64 and Arm64**. Every validity gate, correctness test, and falsification bar passes on both ISAs, and all **15 deterministic work-counter columns match with 0 integer differences** across all four hosts (Author Xeon 8581C, Author Axion Neoverse-V2, Our i7-12700H, and Our GitHub Actions Azure Neoverse-N2).

---

## 1. Independent Arm64 Run (`ubuntu-24.04-arm`, GitHub Actions Run `47843518044`)

### 1.1 Runner Hardware (`lscpu` & Timer Calibration)

| Property | Value |
|---|---|
| CI Run / Commit | GitHub Actions run `47843518044` (`arm64-bench.yml`), commit `82f20e25f28063d3c32a175414513f59441e1b63` |
| Runner OS / Kernel | Ubuntu 24.04.2 LTS (`7.0.0-1020-azure`, `aarch64`), 15 GiB RAM |
| CPU (`lscpu`) | `ARM Neoverse-N2` (Azure Cobalt 100; implementer `0x41`, part `0xd49`, stepping `r0p0`, SVE2) |
| Topology / SMT | 4 physical cores, 1 thread/core (`smt_active = 0`), pinned to core 0 (`taskset -c 0`) |
| Caches (`lscpu`) | L1d 256 KiB (4×64 KiB), L1i 256 KiB (4×64 KiB), L2 4 MiB (4×1 MiB), L3 128 MiB (shared) |
| Timer | `cntvct_el0` @ `1.000000000 GHz` (`cntfrq_el0`, `0.0%` rel. diff., read-pair p50/p90/p99 = `24 ticks` = `24 ns`) |
| Rust / Build | `rustc 1.97.1 (8bab26f4f 2026-07-14)`, `-C target-cpu=native`, LTO fat |
| Wall Time / RSS | `scenario-v1` (`exact_sums=false`): **59s** (58.28s sum of 16 cells), peak RSS **51.6 MB**; `exact_sums=true`: **58s** (58.61s), peak RSS **51.4 MB** |

### 1.2 Offline Verification & Gates
- **`treewalker-exp check-run`**:
  - `scenario-v1-repro-aarch64` (`exact_sums = false`): **`gates: all pass`** (all 16 cells present, schema 6, all timed methods validated, `exact_sums = False`).
  - `scenario-v1-exact-aarch64` (`exact_sums = true`): **`gates: all pass`** (all 16 cells present, schema 6, all timed methods validated, `exact_sums = True`).
- **Artifact SHA-256 check (`cells.json` vs author `scenario-v1-aarch64/cells.json`)**: **128/144 exact SHA-256 matches** (`model_native.txt`, `model_treelite.bin`, `oracle.bin`, `predictions.npy`, `reference.bin`, `entities.npy`, `group_offsets.bin`, `walker_config.json` × 16 cells). As on x86_64, the only 16/144 differing hashes are `test_data.bin` across the 16 cells (1-ULP `libm` difference in `np.power(2.0, rng.uniform(-1, 1))`), with zero effect on predictions, stage oracles, or tree-walk counters.

### 1.3 All 16 Arm64 Cells (`exact_sums = false`) vs. Author Arm (`scenario-v1-aarch64`)

Computed offline via `scripts/verify_scenario_v1.py --local-arch arm` (exact nested-median estimand, 1,000-rep crossed-cluster paired bootstrap; full CSV/JSON in `notes/arm64_gha_scenario_v1_comparison.{csv,json}`):

| k | G | Our Arm64 TW (µs) | Our Arm64 FW (µs) | Our Arm64 Speedup [95% CI] | Author Arm TW (µs) | Author Arm FW (µs) | Author Arm Speedup [95% CI] | Precompute W/(GTL) | Trace W/(GTL) | Pred (d_v+1)/L | d_v | Trace Dev% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 15.89 | 32.19 | **2.03×** [2.01, 2.04] | 13.38 | 23.72 | 1.77× [1.75, 1.79] | 0.351 | 0.413 | 0.188 | 0.50 | +119.98% |
| 1 | 16 | 20.97 | 105.46 | **5.03×** [4.97, 5.07] | 17.86 | 79.66 | 4.46× [4.41, 4.50] | 0.183 | 0.245 | 0.188 | 0.50 | +30.68% |
| 1 | 64 | 38.98 | 391.26 | **10.04×** [9.94, 10.07] | 38.39 | 297.26 | 7.74× [7.67, 7.79] | 0.140 | 0.202 | 0.188 | 0.50 | +7.75% |
| 1 | 128 | 63.47 | 764.99 | **12.05×** [11.95, 12.12] | 63.17 | 581.60 | **9.21×** [9.12, 9.25] | 0.133 | 0.195 | 0.188 | 0.50 | **+3.89%** |
| 2 | 4 | 19.86 | 33.81 | **1.70×** [1.69, 1.72] | 16.74 | 24.63 | 1.47× [1.46, 1.48] | 0.359 | 0.502 | 0.268 | 1.15 | +87.11% |
| 2 | 16 | 26.49 | 110.38 | **4.17×** [4.14, 4.21] | 22.65 | 84.25 | 3.72× [3.69, 3.75] | 0.186 | 0.329 | 0.268 | 1.15 | +22.61% |
| 2 | 64 | 45.50 | 403.97 | **8.88×** [8.83, 8.93] | 45.17 | 311.70 | 6.90× [6.86, 6.95] | 0.141 | 0.284 | 0.268 | 1.15 | +5.75% |
| 2 | 128 | 72.43 | 784.12 | **10.83×** [10.77, 10.90] | 72.33 | 605.92 | **8.38×** [8.32, 8.42] | 0.133 | 0.276 | 0.268 | 1.15 | **+2.88%** |
| 4 | 4 | 25.07 | 35.10 | **1.40×** [1.38, 1.41] | 22.07 | 26.72 | 1.21× [1.20, 1.23] | 0.375 | 0.635 | 0.386 | 2.09 | +64.61% |
| 4 | 16 | 34.83 | 117.71 | **3.38×** [3.34, 3.41] | 31.77 | 93.14 | 2.93× [2.91, 2.98] | 0.193 | 0.453 | 0.386 | 2.09 | +17.44% |
| 4 | 64 | 58.23 | 429.32 | **7.37×** [7.29, 7.41] | 57.24 | 341.79 | 5.97× [5.91, 6.02] | 0.143 | 0.403 | 0.386 | 2.09 | +4.50% |
| 4 | 128 | 89.12 | 828.68 | **9.30×** [9.21, 9.36] | 89.45 | 658.92 | **7.37×** [7.30, 7.44] | 0.135 | 0.395 | 0.386 | 2.09 | **+2.27%** |
| 8 | 4 | 30.99 | 36.49 | **1.18×** [1.17, 1.19] | 27.96 | 29.04 | 1.04× [1.03, 1.05] | 0.401 | 0.875 | 0.601 | 3.81 | +45.55% |
| 8 | 16 | 48.36 | 128.28 | **2.65×** [2.62, 2.68] | 43.65 | 104.76 | 2.40× [2.36, 2.41] | 0.205 | 0.679 | 0.601 | 3.81 | +13.01% |
| 8 | 64 | 79.78 | 464.38 | **5.82×** [5.76, 5.90] | 77.68 | 386.16 | 4.97× [4.91, 5.05] | 0.148 | 0.622 | 0.601 | 3.81 | +3.49% |
| 8 | 128 | 120.56 | 898.70 | **7.45×** [7.31, 7.56] | 119.95 | 746.21 | **6.22×** [6.14, 6.33] | 0.138 | 0.611 | 0.601 | 3.81 | **+1.78%** |

**Microarchitectural observation (Neoverse-N2 vs. Neoverse-V2)**:
- At `G = 128`, TreeWalker's absolute latency on Azure Neoverse-N2 matches Google Axion Neoverse-V2 within **0.5%** across all four `k` values (`63.47` vs `63.17 µs`; `72.43` vs `72.33 µs`; `89.12` vs `89.45 µs`; `120.56` vs `119.95 µs`), with tight ±0.5–1.5% bootstrap CIs.
- The full walk is ~20–32% slower on Neoverse-N2 (`765–899 µs`) than on the wider-issue Neoverse-V2 (`582–746 µs`), causing all 16 Arm64 Neoverse-N2 speedups (`12.05 / 10.83 / 9.30 / 7.45×` at `G=128`) to sit **above** the authors' Neoverse-V2 95% CIs (`9.21 / 8.38 / 7.37 / 6.22×`). As with local x86_64, higher speedup on a different CPU microarchitecture is **consistent with the claim, not a contradiction**.

### 1.4 Arm64 `exact_sums = true` (v2/v3 default) vs. `exact_sums = false` (camera-ready)

| k | G | Arm64 f64 TW (µs) | Arm64 exact TW (µs) | exact/f64 | Arm64 f64 Speedup | Arm64 exact Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 15.89 | 16.31 | 1.03× | 2.03× | 1.96× |
| 1 | 16 | 20.97 | 18.66 | 0.89× | 5.03× | 5.68× |
| 1 | 64 | 38.98 | 22.56 | 0.58× | 10.04× | 17.38× |
| 1 | 128 | 63.47 | 33.39 | **0.53×** | 12.05× | **22.93×** |
| 2 | 4 | 19.86 | 19.85 | 1.00× | 1.70× | 1.65× |
| 2 | 16 | 26.49 | 24.40 | 0.92× | 4.17× | 4.50× |
| 2 | 64 | 45.50 | 31.09 | 0.68× | 8.88× | 12.96× |
| 2 | 128 | 72.43 | 49.44 | **0.68×** | 10.83× | **15.85×** |
| 4 | 4 | 25.07 | 25.87 | 1.03× | 1.40× | 1.36× |
| 4 | 16 | 34.83 | 35.02 | 1.00× | 3.38× | 3.37× |
| 4 | 64 | 58.23 | 47.51 | 0.82× | 7.37× | 9.04× |
| 4 | 128 | 89.12 | 82.58 | **0.93×** | 9.30× | **10.06×** |
| 8 | 4 | 30.99 | 31.73 | 1.02× | 1.18× | 1.15× |
| 8 | 16 | 48.36 | 49.90 | 1.03× | 2.65× | 2.59× |
| 8 | 64 | 79.78 | 73.56 | 0.92× | 5.82× | 6.36× |
| 8 | 128 | 120.56 | 134.32 | **1.11×** | 7.45× | **6.71×** |

On Arm64, enabling `exact_sums = true` cuts `k=1, G=128` TreeWalker latency almost in half (`33.39 µs` vs `63.47 µs`, `1.90×` faster, matching the authors' README note that disabling exact sums slows Arm down by ~1.6× on low-`k` `G=128` workloads) and raises speedup to `22.93×`, while adding slight overhead at `k=8, G=128` (`1.11×`).

---

## 2. Four-Way Deterministic Work-Counter Identity

Verified across all **15 integer counter columns** (`counters_version`, `constant_steps`, `varying_splits`, `unsplit_skips`, `recursive_calls`, `leaf_hits`, `leaf_adds`, `partition_row_evals`, `scan_row_evals`, `scan_compares`, `scan_missing_checks`, `precompute_row_evals`, `precompute_sort_compares`, `precompute_sweep_compares`, `precompute_mask_writes`) × 16 cells × 2 evaluators (`all-on`, `disable_varying_precompute`):

| Comparison Pair (`exact_sums = false`) | Counter Columns Checked | Total Cell×Variant Rows | Integer Differences | Status |
|---|---:|---:|---:|---|
| Our Arm64 (`Neoverse-N2`) vs. Author Arm (`Neoverse-V2`) | 15 | 32 | **0** | **EXACT MATCH** |
| Our Arm64 (`Neoverse-N2`) vs. Author Intel (`Xeon 8581C`) | 15 | 32 | **0** | **EXACT MATCH** |
| Our Arm64 (`Neoverse-N2`) vs. Our x86_64 (`i7-12700H`) | 15 | 32 | **0** | **EXACT MATCH** |
| Author Intel (`Xeon 8581C`) vs. Author Arm (`Neoverse-V2`) | 15 | 32 | **0** | **EXACT MATCH** |

---

## 3. Final Combined x86_64 + Arm64 Verdict Table (`scenario-v1`, `exact_sums = false`)

| k | G | Our x86_64 (i7-12700H) | Author Intel (Xeon 8581C) | Our Arm64 (Neoverse-N2) | Author Arm (Neoverse-V2) | Precompute W/(GTL) | Trace W/(GTL) | Pred (d_v+1)/L | d_v | Trace Dev% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 2.06× [2.03, 2.10] | 1.96× [1.93, 1.97] | 2.03× [2.01, 2.04] | 1.77× [1.75, 1.79] | 0.351 | 0.413 | 0.188 | 0.50 | +119.98% |
| 1 | 16 | 5.45× [5.37, 5.54] | 5.16× [5.12, 5.20] | 5.03× [4.97, 5.07] | 4.46× [4.41, 4.50] | 0.183 | 0.245 | 0.188 | 0.50 | +30.68% |
| 1 | 64 | 12.00× [11.64, 12.54] | 11.79× [11.70, 11.89] | 10.04× [9.94, 10.07] | 7.74× [7.67, 7.79] | 0.140 | 0.202 | 0.188 | 0.50 | +7.75% |
| **1** | **128** | **16.98×** [16.60, 17.21] | **15.15×** [15.07, 15.31] | **12.05×** [11.95, 12.12] | **9.21×** [9.12, 9.25] | **0.133** | **0.195** | **0.188** | **0.50** | **+3.89%** |
| 2 | 4 | 1.60× [1.59, 1.63] | 1.60× [1.59, 1.61] | 1.70× [1.69, 1.72] | 1.47× [1.46, 1.48] | 0.359 | 0.502 | 0.268 | 1.15 | +87.11% |
| 2 | 16 | 4.10× [4.04, 4.29] | 4.16× [4.14, 4.19] | 4.17× [4.14, 4.21] | 3.72× [3.69, 3.75] | 0.186 | 0.329 | 0.268 | 1.15 | +22.61% |
| 2 | 64 | 10.23× [10.09, 10.37] | 10.00× [9.94, 10.07] | 8.88× [8.83, 8.93] | 6.90× [6.86, 6.95] | 0.141 | 0.284 | 0.268 | 1.15 | +5.75% |
| **2** | **128** | **14.04×** [13.79, 14.20] | **12.82×** [12.71, 12.89] | **10.83×** [10.77, 10.90] | **8.38×** [8.32, 8.42] | **0.133** | **0.276** | **0.268** | **1.15** | **+2.88%** |
| 4 | 4 | 1.25× [1.23, 1.26] | 1.29× [1.27, 1.30] | 1.40× [1.38, 1.41] | 1.21× [1.20, 1.23] | 0.375 | 0.635 | 0.386 | 2.09 | +64.61% |
| 4 | 16 | 3.17× [3.13, 3.21] | 3.21× [3.19, 3.24] | 3.38× [3.34, 3.41] | 2.93× [2.91, 2.98] | 0.193 | 0.453 | 0.386 | 2.09 | +17.44% |
| 4 | 64 | 7.94× [7.63, 8.14] | 8.01× [7.93, 8.07] | 7.37× [7.29, 7.41] | 5.97× [5.91, 6.02] | 0.143 | 0.403 | 0.386 | 2.09 | +4.50% |
| **4** | **128** | **10.67×** [10.51, 10.81] | **10.32×** [10.21, 10.45] | **9.30×** [9.21, 9.36] | **7.37×** [7.30, 7.44] | **0.135** | **0.395** | **0.386** | **2.09** | **+2.27%** |
| 8 | 4 | 1.03× [1.02, 1.05] | 1.08× [1.07, 1.10] | 1.18× [1.17, 1.19] | 1.04× [1.03, 1.05] | 0.401 | 0.875 | 0.601 | 3.81 | +45.55% |
| 8 | 16 | 2.51× [2.47, 2.55] | 2.57× [2.55, 2.61] | 2.65× [2.62, 2.68] | 2.40× [2.36, 2.41] | 0.205 | 0.679 | 0.601 | 3.81 | +13.01% |
| 8 | 64 | 5.98× [5.91, 6.13] | 6.17× [6.09, 6.28] | 5.82× [5.76, 5.90] | 4.97× [4.91, 5.05] | 0.148 | 0.622 | 0.601 | 3.81 | +3.49% |
| **8** | **128** | **8.01×** [7.83, 8.17] | **8.12×** [7.91, 8.24] | **7.45×** [7.31, 7.56] | **6.22×** [6.14, 6.33] | **0.138** | **0.611** | **0.601** | **3.81** | **+1.78%** |

### Final Falsification Bar Summary (Claim Card `2610.03939`)

| Criterion | x86_64 (i7-12700H) | Arm64 (Neoverse-N2) | Verdict |
|---|---|---|---|
| Beats full walk in all 16 `(k, G)` cells | **16/16** (`1.03×–16.98×`) | **16/16** (`1.18×–12.05×`) | **PASS** |
| Beats full walk for all `G ≥ 16` | **12/12** (`2.51×–16.98×`) | **12/12** (`2.65×–12.05×`) | **PASS** |
| Speedup monotonically rises with `G` for every `k` | **4/4** (`k=1,2,4,8`) | **4/4** (`k=1,2,4,8`) | **PASS** |
| Minimum speedup at `G = 128` ≥ `2.0×` (falsification bar) | **8.01×** (`4.0×` bar) | **7.45×** (`3.7×` bar) | **PASS** |
| Deterministic work-counter diffs vs. author Intel & Arm | **0** (all 15 columns) | **0** (all 15 columns) | **PASS** |
| Trace work ratio at `G = 128` vs. `(d_v + 1)/L` (`L=8`) | `+1.78%` to `+3.89%` | `+1.78%` to `+3.89%` | **PASS** |
| **Overall Claim Verdict** | **SUPPORTED** | **SUPPORTED** | **SUPPORTED (x86_64 + Arm64)** |

### Summary Artifacts
- Compact Arm64 comparison tables: `notes/arm64_gha_scenario_v1_comparison.csv`, `notes/arm64_gha_scenario_v1_comparison.json`
- Compact x86_64 comparison tables: `notes/local_x86_64_scenario_v1_comparison.csv`, `notes/local_x86_64_scenario_v1_comparison.json`
- Raw packed Arm64 & x86_64 Parquet runs kept locally (gitignored) under `notes/arm64_artifact/` and `experiments/data/runs/scenario-v1-{repro,exact}-x86_64/`.
