# Credit what-if summary (intel)

Dataset: UCI Default of Credit Card Clients (OpenML 42477). Model: LightGBM T=500, L=8. Each cell: G scenarios for each base row, k perturbed features. Latency: the median over blocks of each block's median time per group. Speedup: the full walk's latency over TreeWalker's, with its 95% bootstrap interval (entities and rounds resampled, paired). Work ratio: TreeWalker's work per group under the default (precompute) evaluator over G*T*L (asymptote 1/L).

Trace ratio: the trace evaluator's work per group (partition row evaluations for the predicate work) over G*T*L; predicted: (d_v+1)/L, Corollary 1's trace asymptote under the same G*T*L baseline (L = 8); d_v: partition row evaluations over G*T per group.

| k | G | TW latency us/group | full walk latency us/group | speedup | 95% interval | work ratio | trace ratio | predicted (d_v+1)/L | d_v |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 21.59 | 42.29 | 1.96x | [1.93, 1.97] | 0.351 | 0.413 | 0.188 | 0.50 |
| 1 | 16 | 27.08 | 139.81 | 5.16x | [5.12, 5.20] | 0.183 | 0.245 | 0.188 | 0.50 |
| 1 | 64 | 44.07 | 519.72 | 11.79x | [11.70, 11.89] | 0.140 | 0.202 | 0.188 | 0.50 |
| 1 | 128 | 67.25 | 1019.08 | 15.15x | [15.07, 15.31] | 0.133 | 0.195 | 0.188 | 0.50 |
| 2 | 4 | 27.14 | 43.53 | 1.60x | [1.59, 1.61] | 0.359 | 0.502 | 0.268 | 1.15 |
| 2 | 16 | 35.11 | 146.12 | 4.16x | [4.14, 4.19] | 0.186 | 0.329 | 0.268 | 1.15 |
| 2 | 64 | 53.97 | 539.70 | 10.00x | [9.94, 10.07] | 0.141 | 0.284 | 0.268 | 1.15 |
| 2 | 128 | 82.11 | 1052.42 | 12.82x | [12.71, 12.89] | 0.133 | 0.276 | 0.268 | 1.15 |
| 4 | 4 | 35.90 | 46.30 | 1.29x | [1.27, 1.30] | 0.375 | 0.635 | 0.386 | 2.09 |
| 4 | 16 | 49.22 | 158.17 | 3.21x | [3.19, 3.24] | 0.193 | 0.453 | 0.386 | 2.09 |
| 4 | 64 | 72.11 | 577.51 | 8.01x | [7.93, 8.07] | 0.143 | 0.403 | 0.386 | 2.09 |
| 4 | 128 | 108.69 | 1121.59 | 10.32x | [10.21, 10.45] | 0.135 | 0.395 | 0.386 | 2.09 |
| 8 | 4 | 45.38 | 49.05 | 1.08x | [1.07, 1.10] | 0.401 | 0.875 | 0.601 | 3.81 |
| 8 | 16 | 67.79 | 174.24 | 2.57x | [2.55, 2.61] | 0.205 | 0.679 | 0.601 | 3.81 |
| 8 | 64 | 103.13 | 636.80 | 6.17x | [6.09, 6.28] | 0.148 | 0.622 | 0.601 | 3.81 |
| 8 | 128 | 152.25 | 1236.69 | 8.12x | [7.91, 8.24] | 0.138 | 0.611 | 0.601 | 3.81 |
