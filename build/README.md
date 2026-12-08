---
pretty_name: "TreeWalker Cross-Host Benchmark Kit (arXiv:2610.03939)"
license: other
license_name: mit-and-cc-by-4.0
license_link: LICENSE
task_categories:
  - tabular-classification
  - other
tags:
  - neurips-2026
  - reproducibility
  - tree-ensembles
  - gbdt
  - benchmark
  - x86_64
  - arm64
  - treewalker
size_categories:
  - 1M<n<10M
configs:
  - config_name: summary
    default: true
    data_files:
      - split: test
        path: data/summary.parquet
  - config_name: hosts
    data_files:
      - split: test
        path: data/hosts.parquet
  - config_name: counters
    data_files:
      - split: test
        path: data/counters.parquet
  - config_name: samples
    data_files:
      - split: test
        path: data/samples.parquet
  - config_name: credit_dataset
    data_files:
      - split: train
        path: data/credit_openml_42477.parquet
---

# TreeWalker Cross-Host Benchmark Kit (`arXiv:2610.03939`)

A portable, license-audited open benchmark kit for reproducing and extending **Table 10 (Appendix F)** of *TreeWalker: Partial Evaluation for Grouped Tree-Ensemble Inference* (Karatay & Newman, NeurIPS 2026; [arXiv:2610.03939v2](https://arxiv.org/abs/2610.03939v2)).

This kit bundles:
1. **Raw paired timing samples and deterministic work counters** across **4 hosts and 2 ISAs** (`x86_64` and `aarch64`):
   - `author_intel_xeon_8581c` — Authors' GCE `c4-standard-32` Intel Xeon Platinum 8581C (`scenario-v1-x86_64` + `retime-r8`, MIT)
   - `author_arm_neoverse_v2` — Authors' GCE `c4a-highmem-16` Google Axion Neoverse-V2 (`scenario-v1-aarch64`, MIT)
   - `repro_x86_i7_12700h` — Our independent WSL2 Ubuntu 26.04 `12th Gen Intel Core i7-12700H` run (`exact_sums=false` and `exact_sums=true`)
   - `repro_arm_neoverse_n2` — Our independent GitHub Actions `ubuntu-24.04-arm` Azure Cobalt 100 `ARM Neoverse-N2` run (`exact_sums=false` and `exact_sums=true`, run `47843518044`)
2. **A machine-readable schema** (`schema.json`) with exact row counts, column types, licenses, and SHA-256 checksums.
3. **A standalone host verifier** (`verify_host.py`) so anyone can benchmark a new CPU, verify **0 integer counter differences** across all 15 deterministic TreeWalker counter columns, and check all claim-card falsification bars.
4. **A verified Parquet mirror of the UCI Credit Card Default dataset** (`data/credit_openml_42477.parquet`, CC BY 4.0, DOI `10.24432/C55S3H`, SHA-256 `07d788ff41012cdf03d6b9d7471aaf4d446431f3a0aa960f5ddcda97c9fa37c0`), included because OpenML's legacy ARFF download URL used by the authors' `neurips2026-final` tag currently returns HTTP 404.

## Dataset Configs & Schema (`schema.json`)

| Config | File | Rows | License | Contents |
|---|---|---:|---|---|
| `summary` *(default)* | `data/summary.parquet` | 96 | MIT | Per-`(host_id, exact_sums, k, G)` nested-median latencies, speedups, 95% bootstrap CIs, precompute & trace work ratios, `(d_v+1)/L`, `d_v`, and trace deviation % (64 `exact_sums=false` rows across 4 hosts + 32 `exact_sums=true` rows across 2 repro hosts). |
| `hosts` | `data/hosts.parquet` | 4 | MIT | CPU model, ISA, OS kernel, `rustc`, `rustflags`, SMT state, pinned CPU, timer counter/Hz, and source commit per host. |
| `counters` | `data/counters.parquet` | 384,000 | MIT | Raw per-group deterministic work counters (15 integer counter columns; 4 hosts × 16 cells × 2 evaluators × 2,000 groups for `exact_sums=false` + 2 repro hosts for `exact_sums=true`). |
| `samples` | `data/samples.parquet` | 1,717,760 | MIT | Raw per-group paired A-B-B-A timing samples (`ticks`, `timer_hz`, `block`, `batch`, `group`, `method`, `variant`) across all 4 hosts (`exact_sums=false`). |
| `credit_dataset` | `data/credit_openml_42477.parquet` | 30,000 | CC BY 4.0 | Exact OpenML 42477 Parquet mirror of UCI Default of Credit Card Clients (Yeh & Lien, 2009; `id`, `x1..x23`, `y`). |

## Usage: Load with `datasets` & Run the Verifier

```python
from datasets import load_dataset

# Replace "./build" with the Hub repo ID once published
KIT = "./build"

summary = load_dataset(KIT, "summary", split="test").to_pandas()
g128 = summary[(~summary["exact_sums"]) & (summary["G"] == 128)]
print(g128.pivot(index="host_id", columns="k", values="speedup").round(2))

# Load deterministic work counters and check 4-host exact identity
counters = load_dataset(KIT, "counters", split="test")
print("Counters rows:", len(counters), "columns:", counters.column_names[:8])

# Load raw timing samples and the credit dataset Parquet mirror
samples = load_dataset(KIT, "samples", split="test")
credit = load_dataset(KIT, "credit_dataset", split="train")
print("Samples rows:", len(samples), "| Credit rows:", len(credit))
```

Run the standalone kit & new-host verifier:

```bash
# 1. Verify SHA-256s, 4-host 0-diff counter identity, and all falsification bars
python build/verify_host.py --kit build

# 2. Verify a newly benchmarked packed scenario-v1 run from your own CPU
python build/verify_host.py --kit build \
    --run-dir experiments/data/runs/scenario-v1-repro-x86_64 \
    --host-id my_cpu
```

## Licensing & Attribution

- **Benchmark kit code, verifier, schema, and measurements (`summary`, `hosts`, `counters`, `samples`):** **MIT License** (`LICENSE`). Authors' original `scenario-v1-{x86_64,retime-r8-x86_64,aarch64}` measurements are Copyright (c) 2026 Shopify Inc., redistributed under MIT per upstream `LICENSE` and `README.md`.
- **UCI Default of Credit Card Clients mirror (`data/credit_openml_42477.parquet`):** **Creative Commons Attribution 4.0 International (CC BY 4.0)**, DOI [`10.24432/C55S3H`](https://doi.org/10.24432/C55S3H) (also listed CC0 on OpenML 42477). Please cite:
  > Yeh, I.-C., & Lien, C.-H. (2009). The comparisons of data mining techniques for the predictive accuracy of probability of default of credit card clients. *Expert Systems with Applications*, 36(2), 2473–2480.

## Takeaways (written by the human participant)

_To be written by the human participant before submission._
