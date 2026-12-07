# Checkpoint 1 Changes (`readme_ckpt1.md`)

This file summarizes every local change made on top of `Shopify/treewalker` @ tag `neurips2026-final` (`e7fdd9c`) for Checkpoint 1. All original code paths remain unchanged by default.

## 1. Opt-in OpenML 42477 Parquet Fallback
- **WHERE**: `experiments/treewalker_exp/datasets.py`
- **WHAT**: Added `CREDIT_PARQUET_SOURCE` (pinned to OpenML's official `https://openml.org/datasets/0004/42477/dataset_42477.pq`, SHA-256 `07d788ff41012cdf03d6b9d7471aaf4d446431f3a0aa960f5ddcda97c9fa37c0`) and Parquet loading inside `load_credit()`, enabled **only** when `TREEWALKER_CREDIT_SOURCE=parquet` is set in the environment. Default behavior keeps the original ARFF source and parser untouched.
- **HOW IT HELPS**: OpenML's legacy ARFF download URL (`.../21854402/default-of-credit-card-clients.arff`) currently returns HTTP 404, blocking clean reproduction of `scenario-v1`. Opting into the official Parquet mirror unblocks data preparation while reproducing the exact trained model (`model_native.txt` / `model_treelite.bin`), stage oracle, reference predictions, and all 16 cells' deterministic work counters bit-for-bit.

## 2. Automated `scenario-v1` Verification & Cross-Architecture Comparison Script
- **WHERE**: `scripts/verify_scenario_v1.py`
- **WHAT**: Standalone CLI that compares any packed local `scenario-v1` run (and optional `exact_sums=true` comparison run) against the authors' committed `scenario-v1-{x86_64,retime-r8-x86_64,aarch64}` Parquet runs using `treewalker_exp`'s exact nested-median estimand and crossed-cluster bootstrap, checks exact integer counter identity across all 16 cells × 2 variants, computes precompute and trace work ratios vs `(d_v + 1)/L`, evaluates all claim-card falsification checks, and exports compact CSV/JSON summaries.
- **HOW IT HELPS**: Provides a fast (<200 MB RAM), reproducible, machine-independent verifier for both local x86_64 and GitHub Actions Arm64 runs, forming the core of the Open Artifact benchmark kit.

## 3. GitHub Actions Arm64 Benchmark Workflow (Draft, Not Pushed)
- **WHERE**: `.github/workflows/arm64-bench.yml`
- **WHAT**: `workflow_dispatch` workflow targeting `ubuntu-24.04-arm` (`lfs: false`, since our fork skips pushing the 1.6 GB Git LFS data) that installs Rust `1.97.1` and Python `3.14`, runs `cargo test --release`, prepares and validates `scenario-v1` via `TREEWALKER_CREDIT_SOURCE=parquet`, executes the full 16-cell suite pinned to core 0 (`exact_sums=false` plus optional `exact_sums=true`), runs `check-run`, `summarize`, and `scripts/verify_scenario_v1.py --no-author` (reading zero committed LFS Parquet files), and uploads the packed Parquet runs and CSV/JSON summaries as a workflow artifact for offline author-data comparison.
- **HOW IT HELPS**: Enables zero-cost, independent Arm64 verification of the Table 10 Arm column in Checkpoint 2 without needing a GCE Axion VM.

## 4. Checkpoint 1 Notes, Summary Data & `.gitignore` Update
- **WHERE**: `notes/ckpt1_log.md`, `notes/ckpt1_report.md`, `notes/local_x86_64_scenario_v1_comparison.{csv,json}`, `notes/scenario_credit_{intel,arm}_author.md`, `.gitignore`
- **WHAT**: Honest command/failure trace (`ckpt1_log.md`), full 16-cell comparison report with `lscpu` hardware details and CPU-hour estimates (`ckpt1_report.md`), compact machine-readable comparison tables, reproduced author Intel/Arm markdown tables, and `.gitignore` rules for local raw packed runs (`experiments/data/runs/scenario-v1-{repro,exact}-*/`).
- **HOW IT HELPS**: Preserves the complete audit trail and small summary artifacts in git while keeping multi-MB local Parquet files out of commit history.
