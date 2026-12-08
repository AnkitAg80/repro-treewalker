# Checkpoint 4 Report — TreeWalker (`arXiv:2610.03939`)

**Lane:** TreeWalker (`repos/treewalker`, `Shopify/treewalker` @ tag `neurips2026-final`, commit `e7fdd9c`)  
**Verdict:** **Verified** on both **x86_64** (`i7-12700H`, WSL2) and **Arm64** (`Neoverse-N2`, GitHub Actions `ubuntu-24.04-arm`, run `47843518044`).  
**Status:** Both **(A) Reproduction Space (`space/`)** and **(B) Open Artifact Hub Dataset Kit (`build/`)** are built, verified locally, license-audited, and committed locally on `main` (nothing pushed or published).

---

## 1. (A) Reproduction Space (`space/`)

### Files Built
- `space/README.md`: HF Space card with YAML front-matter (`sdk: gradio`, `sdk_version: "6.33.0"`, `python_version: "3.12"`, `app_file: app.py`, `license: mit`), verdict, start-to-finish commands, declared quick-mode scale-down, Agent Trace Dataset placeholder link, and `## Takeaways (written by the human participant)` placeholder.
- `space/requirements.txt`: Exact pinned versions tested locally (`gradio==6.33.0`, `plotly==7.2.0`, `pandas==3.1.2`, `numpy==2.5.5`).
- `space/run_repro.py` (+ `space/run_repro.sh`):
  - `--mode quick` (`< 1 s` on CPU): validates all committed 4-host JSON verification files (`notes/` or standalone `space/data/`) and runs a live deterministic Python partial-evaluation work-counter check on a declared scaled-down micro-ensemble (`T=64, L=8, 40 groups` vs. full `T=500, L=8, 2,000 groups`).
  - `--mode full`: builds/tests Rust `1.97.1`, sets `TREEWALKER_CREDIT_SOURCE=parquet` (handling OpenML's HTTP 404 legacy ARFF URL) and `OMP_WAIT_POLICY=PASSIVE`, prepares & validates all 16 `scenario-v1` cells, runs pinned to core 0, packs, runs `check-run`, and invokes `scripts/verify_scenario_v1.py`. Expected wall time: `~0.35 CPU-h` cold (`~0.06 CPU-h` warm), `0 GPU-h`.
- `space/app.py`: Gradio `6.33.0` app with 4 tabs (Verdict & Results with interactive Plotly charts & 95% CIs + `exact_sums` accordion, Work-Ratio & 4-Host Counter Verifier with live `<5s` Quick Verifier button, Full Logs & Failures Browser, and Reproduce Start-to-Finish). Every displayed number is loaded dynamically from committed JSON files — zero hardcoded result numbers.
- `space/data/`: Standalone copies of committed `notes/` JSON/CSV/MD summaries and logs + `arm64_host_info.txt` (~85 KB total).

### Local Verification Results
- `python space/run_repro.py --mode quick` (Python `3.12.16`): **PASS in `0.71 s`**, verified x86_64 (`16.98 / 14.04 / 10.67 / 8.01×`), Arm64 (`12.05 / 10.83 / 9.30 / 7.45×`), 0 counter diffs vs. authors, exact cross-ISA work-ratio match across all 16 cells, and live micro-ensemble `(d_v+1)/L` convergence within 4.6–5.3% at `G=128`.
- `python space/app.py` (`gradio==6.33.0`, `plotly==7.2.0`, `pandas==3.1.2`, `numpy==2.5.5`): launched locally on `127.0.0.1:7860`, verified `HTTP 200 OK` (`70,757` bytes HTML) and `/gradio_api/info` JSON schema, then stopped cleanly.

---

## 2. (B) Build Entry — Open Artifact Hub Dataset (`build/`)

**Dataset Name:** TreeWalker Cross-Host Benchmark Kit (`arXiv:2610.03939`)  
**Total Size:** `16.56 MB` across 5 Parquet configs (generated deterministically by `scripts/build_dataset_kit.py`).

### Configs & Integrity
| Config | File | Rows | Size | SHA-256 (prefix) | License |
|---|---|---:|---:|---|---|
| `summary` *(default)* | `data/summary.parquet` | 96 | 0.01 MB | `32c784dde1ef` | MIT |
| `hosts` | `data/hosts.parquet` | 4 | 0.01 MB | `941aaf2a0351` | MIT |
| `counters` | `data/counters.parquet` | 384,000 | 2.32 MB | `c09d71c3f732` | MIT |
| `samples` | `data/samples.parquet` | 1,717,760 | 12.40 MB | `318a100dec3d` | MIT |
| `credit_dataset` | `data/credit_openml_42477.parquet` | 30,000 | 1.83 MB | `07d788ff4101` | CC BY 4.0 |

### License Audit
1. **Upstream Shopify/treewalker measurements (`scenario-v1-{x86_64,retime-r8-x86_64,aarch64}`):** Verified **MIT License** (`LICENSE`, `Copyright (c) 2026 Shopify Inc.`; `README.md:585` explicitly states MIT covers both code and released measurements). Included with copyright notice in `build/LICENSE` and `build/README.md`.
2. **UCI Default of Credit Card Clients mirror (`data/credit_openml_42477.parquet`):** Verified **Creative Commons Attribution 4.0 International (CC BY 4.0)** directly from `https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients` (DOI `10.24432/C55S3H`, Yeh & Lien 2009; also listed CC0 on OpenML 42477). Redistribution permitted with attribution — full citation and license included in `build/LICENSE` and `build/README.md`.

### Local Verification Results
- **HF `datasets` (`5.2.0`) snippet test against `./build`:** Loaded **all 5 configs** natively (`summary=96`, `hosts=4`, `counters=384,000`, `samples=1,717,760`, `credit_dataset=30,000`) and printed the exact 4-host `G=128` speedup pivot table matching `notes/ckpt2_report.md`.
- **`python build/verify_host.py --kit build`:** Verified all 5 Parquet SHA-256s + row counts, **0 integer diffs across all 4 hosts × 15 counter columns × 32 cell-variants**, and `VERIFIED` on all 4 hosts.
- **New-host addition test (`--run-dir .../scenario-v1-repro-aarch64 --host-id test_new_arm64`):** Verified `Deterministic counter identity = True` and `G=128: 12.05x / 10.82x / 9.30x / 7.46x | all_16>1x=True | monotonic=True | verdict=VERIFIED`.

---

## 3. Ready for Human Review & Moderator Publishing
- Both `space/README.md`, `space/app.py`, and `build/README.md` contain clearly marked `## Takeaways (written by the human participant)` placeholder sections (no agent-written takeaways).
- `space/README.md` and `space/app.py` include the Agent Trace Dataset link placeholder for the moderator to fill in upon Hub publication.
- No files pushed or published; all changes committed locally on `main`.

## 4. Review Fixes (Grok / `t1r`)
- Corrected CPU-hour statements in `space/app.py`, `space/README.md`, and `space/run_repro.py` to separate exact measured timings (`3m41s` / `0.06 CPU-h` x86_64 vs `59s` / `0.016 CPU-h` Arm64 for `exact_sums=false`; `3m52s` / `58s` for `exact_sums=true`; ~13.5 min cold build & prep; `0 GPU-h`) and aligned quick-mode labels (`< 10 s`) and relative paths (`python run_repro.py --mode quick`).
- Updated `build/README.md` YAML front-matter from `license: mit` to `license: other` (`license_name: mit-and-cc-by-4.0`, `license_link: LICENSE`) to accurately cover both MIT measurements and the CC BY 4.0 credit dataset mirror, with per-config licenses listed in the table.
- Switched `space/app.py` from `demo.launch(server_name="127.0.0.1", server_port=7860)` to `demo.launch()` so HF Spaces' `GRADIO_SERVER_NAME=0.0.0.0` works out of the box.
- Added `build/.gitattributes` marking `*.parquet` as Git LFS for HF Hub upload (`samples.parquet` is 12.4 MB > 10 MB non-LFS Hub limit). Re-tested all local checks cleanly.
