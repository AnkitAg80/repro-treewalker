# Credit what-if summary (arm)

Dataset: UCI Default of Credit Card Clients (OpenML 42477). Model: LightGBM T=500, L=8. Each cell: G scenarios for each base row, k perturbed features. Latency: the median over blocks of each block's median time per group. Speedup: the full walk's latency over TreeWalker's, with its 95% bootstrap interval (entities and rounds resampled, paired). Work ratio: TreeWalker's work per group under the default (precompute) evaluator over G*T*L (asymptote 1/L).

Trace ratio: the trace evaluator's work per group (partition row evaluations for the predicate work) over G*T*L; predicted: (d_v+1)/L, Corollary 1's trace asymptote under the same G*T*L baseline (L = 8); d_v: partition row evaluations over G*T per group.

| k | G | TW latency us/group | full walk latency us/group | speedup | 95% interval | work ratio | trace ratio | predicted (d_v+1)/L | d_v |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 13.38 | 23.72 | 1.77x | [1.75, 1.79] | 0.351 | 0.413 | 0.188 | 0.50 |
| 1 | 16 | 17.86 | 79.66 | 4.46x | [4.41, 4.50] | 0.183 | 0.245 | 0.188 | 0.50 |
| 1 | 64 | 38.39 | 297.26 | 7.74x | [7.67, 7.79] | 0.140 | 0.202 | 0.188 | 0.50 |
| 1 | 128 | 63.17 | 581.60 | 9.21x | [9.12, 9.25] | 0.133 | 0.195 | 0.188 | 0.50 |
| 2 | 4 | 16.74 | 24.63 | 1.47x | [1.46, 1.48] | 0.359 | 0.502 | 0.268 | 1.15 |
| 2 | 16 | 22.65 | 84.25 | 3.72x | [3.69, 3.75] | 0.186 | 0.329 | 0.268 | 1.15 |
| 2 | 64 | 45.17 | 311.70 | 6.90x | [6.86, 6.95] | 0.141 | 0.284 | 0.268 | 1.15 |
| 2 | 128 | 72.33 | 605.92 | 8.38x | [8.32, 8.42] | 0.133 | 0.276 | 0.268 | 1.15 |
| 4 | 4 | 22.07 | 26.72 | 1.21x | [1.20, 1.23] | 0.375 | 0.635 | 0.386 | 2.09 |
| 4 | 16 | 31.77 | 93.14 | 2.93x | [2.91, 2.98] | 0.193 | 0.453 | 0.386 | 2.09 |
| 4 | 64 | 57.24 | 341.79 | 5.97x | [5.91, 6.02] | 0.143 | 0.403 | 0.386 | 2.09 |
| 4 | 128 | 89.45 | 658.92 | 7.37x | [7.30, 7.44] | 0.135 | 0.395 | 0.386 | 2.09 |
| 8 | 4 | 27.96 | 29.04 | 1.04x | [1.03, 1.05] | 0.401 | 0.875 | 0.601 | 3.81 |
| 8 | 16 | 43.65 | 104.76 | 2.40x | [2.36, 2.41] | 0.205 | 0.679 | 0.601 | 3.81 |
| 8 | 64 | 77.68 | 386.16 | 4.97x | [4.91, 5.05] | 0.148 | 0.622 | 0.601 | 3.81 |
| 8 | 128 | 119.95 | 746.21 | 6.22x | [6.14, 6.33] | 0.138 | 0.611 | 0.601 | 3.81 |
