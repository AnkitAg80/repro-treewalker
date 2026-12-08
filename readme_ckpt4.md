# Checkpoint 4 Changes (`readme_ckpt4.md`)

Summary of local additions in `repos/treewalker` for Checkpoint 4 (Reproduction Space + Open Artifact Hub Dataset Kit). All original upstream code paths remain untouched.

## 1. Reproduction Space (`space/`)
- **WHERE**: `space/app.py`, `space/run_repro.py`, `space/run_repro.sh`, `space/README.md`, `space/requirements.txt`, `space/data/*`
- **WHAT**: Complete Gradio `6.33.0` Reproduction Space loading all Table 10 numbers, 95% CIs, 4-host work-counter checks, and full logs (including recorded failures) dynamically from committed `notes/` files (with bundled copies in `space/data/` for standalone HF Space deployment). Includes `run_repro.py` with `--mode quick` (`0.71 s` CPU verifier + declared scaled-down micro-ensemble demo) and `--mode full` (complete Rust `1.97.1` + OpenML Parquet fallback reproduction).
- **HOW IT HELPS**: Gives judges a single start-to-finish reproduction script, pinned environment, live `<5 s` quick verifier, interactive 4-host results explorer, and full honest logs browser within free 2-vCPU Space limits.

## 2. Open Artifact Hub Dataset Kit (`build/` + `scripts/build_dataset_kit.py`)
- **WHERE**: `build/README.md`, `build/LICENSE`, `build/schema.json`, `build/verify_host.py`, `build/data/{summary,hosts,counters,samples,credit_openml_42477}.parquet`, `scripts/build_dataset_kit.py`
- **WHAT**: License-audited `16.56 MB` Hugging Face Hub dataset ("TreeWalker Cross-Host Benchmark Kit") bundling raw paired timing samples (`1.72M` rows) and all 15 deterministic work-counter columns (`384k` rows) across 4 hosts (Author Intel Xeon 8581C, Author Arm Neoverse-V2, Our x86_64 i7-12700H, Our Arm64 Neoverse-N2), a machine-readable `schema.json`, a standalone new-host verifier (`verify_host.py`), and a verified CC BY 4.0 Parquet mirror of UCI Credit / OpenML 42477 (`30k` rows).
- **HOW IT HELPS**: Solves the dead OpenML ARFF URL (HTTP 404) with a verified CC BY 4.0 Parquet mirror, makes all 4 hosts' raw measurements loadable in one line via `datasets.load_dataset(...)`, and lets any researcher verify and add a new CPU host with `verify_host.py`.

## 3. Checkpoint 4 Report
- **WHERE**: `notes/ckpt4_report.md`, `readme_ckpt4.md`
- **WHAT**: Verification report of all local smoke tests (Gradio `6.33.0` live launch, `run_repro.py --mode quick`, `datasets.load_dataset` across all 5 configs, `verify_host.py` kit + new-host check, MIT & CC BY 4.0 license audit).
- **HOW IT HELPS**: Documents exact tested versions, file checksums, and readiness for human takeaways and moderator publishing.
