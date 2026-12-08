---
title: "TreeWalker (arXiv:2610.03939) — Reproduction Space"
emoji: "🌲"
colorFrom: "green"
colorTo: "blue"
sdk: gradio
sdk_version: "6.33.0"
python_version: "3.12"
app_file: app.py
license: mit
pinned: false
---

# TreeWalker: Partial Evaluation for Grouped Tree-Ensemble Inference (`arXiv:2610.03939`)

**Claim (Table 10, Appendix F):** On the credit-card scenario benchmark (`scenario-v1`, LightGBM `T=500`, `L=8`), TreeWalker beats its same-layout full walk in all 16 `(k, G)` configurations on both Intel and Arm, with `G=128` speedups of `15.15 / 12.82 / 10.32 / 8.12×` (Intel) and `9.21 / 8.38 / 7.37 / 6.22×` (Arm) for `k=1/2/4/8`, and deterministic trace work ratios converging to `(d_v + 1)/L`.

**Verdict:** **Verified** on both **x86_64** (`12th Gen Intel Core i7-12700H`, WSL2 Ubuntu 26.04) and **Arm64** (`ARM Neoverse-N2`, GitHub Actions `ubuntu-24.04-arm`, run `47843518044`). All 16/16 cells beat full walk on both ISAs and rise monotonically with `G`. Our smallest `G=128` speedups are 8.01× (x86_64) and 7.45× (Arm64), well above the 2× falsification line. That line comes from the hackathon claim card, not from the paper, which claims speedup > 1 in all 16 cells. The paper already states that work counters are identical on its two machines (Table 3 caption). We extend this to **0 integer differences across all 15 work-counter columns on 4 hosts**: the authors' Xeon 8581C and Neoverse-V2, plus our i7-12700H and Neoverse-N2. Speedup magnitudes differ by CPU, as the paper's separate Intel and Arm columns already show.

**Protocol differences from the paper (declared):**
- Different machines (paper: GCE Xeon 8581C and Axion Neoverse-V2 with SMT off and all-core turbo).
- SMT was on for our x86 host.
- The sentinel cell and hardware counters were off (`sentinel_every=0`, `hardware_counters=false`).
- We retrained the model instead of reusing the authors' shared artifact. The model, oracle and predictions match by hash, but `test_data.bin` differs by 1 ULP (`libm`).
- The paper doesn't name the code flag `exact_sums`. We used `exact_sums=false`, which is the f64 per-row leaf addition the paper describes (§A.3) and the setting the camera-ready campaign uses. The library default is `true`.

- **Paper:** [arXiv:2610.03939v2](https://arxiv.org/abs/2610.03939v2) (Karatay & Newman, NeurIPS 2026)
- **Authors' code pin:** `Shopify/treewalker` @ tag `neurips2026-final` (`e7fdd9c`)
- **Open Artifact (Build Entry):** TreeWalker Cross-Host Benchmark Kit (`build/`)
- **Agent Trace Dataset:** `[Link to be added by moderator upon Hub publication]`

## Reproducing Start-to-Finish (`run_repro.py`)

### 1. Quick Mode (Free 2-vCPU Space, `< 10 s`)
```bash
# From inside this Space directory (or `python space/run_repro.py --mode quick` from repo root):
python run_repro.py --mode quick
```
**Declared scale-down:** Free CPU Spaces (2 vCPU, no Rust toolchain) cannot compile and run the full 16-cell Rust timing suite in under 60 s. Quick mode (a) verifies every committed 16-cell x86_64 and Arm64 result and cross-ISA work-ratio identity from `notes/` (`data/`), and (b) executes a live deterministic Python work-counter simulation on a scaled-down ensemble (`T=64, L=8, 40 groups` vs. full `T=500, L=8, 2,000 groups`) showing `(d_v+1)/L` and `1/L` convergence in `< 10 s`.

### 2. Full End-to-End Mode (Linux x86_64 or Arm64, `0 GPU-h`)
Requires Linux (`taskset` core pinning), Rust `1.97.1` (`rust-toolchain.toml`), `uv`, and Python `3.14` (`uv.lock`), run from the repository root:
```bash
# Automatically sets TREEWALKER_CREDIT_SOURCE=parquet (OpenML 42477 Parquet mirror,
# because the authors' legacy OpenML ARFF URL returns HTTP 404) and OMP_WAIT_POLICY=PASSIVE.
python space/run_repro.py --mode full --core 0 --exact-sums false --min-rounds 4
```
- **Measured full wall time (`exact_sums=false`):** **3m41s (`0.06 CPU-h`)** on x86_64 (`i7-12700H` WSL2, plus ~13.5 min first-time cold Rust/LTO build & data prep) and **59s (`0.016 CPU-h`)** on Arm64 (`Neoverse-N2` GitHub Actions); the optional `exact_sums=true` pass took **3m52s (`0.06 CPU-h`)** on x86_64 and **58s (`0.016 CPU-h`)** on Arm64 (**0 T4 GPU-hours**).
- **Exact environment pins:** `rust-toolchain.toml` (`rustc 1.97.1`), `uv.lock` (Python `3.14`, `lightgbm==4.7.0`, `treelite==4.7.2`, `polars==1.44.2`), and `space/requirements.txt` (`gradio==6.33.0`, `plotly==7.2.0`, `pandas==3.1.2`, `numpy==2.5.5`).

## Takeaways (written by the human participant)

_To be written by the human participant before submission._
