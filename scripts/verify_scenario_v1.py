#!/usr/bin/env python3
"""Compare a local TreeWalker `scenario-v1` run against the authors' committed
`scenario-v1-{x86_64,aarch64}` runs and verify all claim-card checks.

Usage (from repo root):
    uv run python scripts/verify_scenario_v1.py \
        --local-run experiments/data/runs/scenario-v1-repro-x86_64 \
        --exact-run experiments/data/runs/scenario-v1-exact-x86_64 \
        --out-dir notes
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import polars as pl

from treewalker_exp import results, tables


def _index_speedups(
    df: pl.DataFrame,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    tw = {
        r["cell"]: r
        for r in results.rows(df, "treewalker", "all-on").iter_rows(named=True)
    }
    fw = {
        r["cell"]: r
        for r in results.rows(df, "treewalker_fullwalk").iter_rows(named=True)
    }
    return tw, fw


def _work_metrics(run_dir: Path) -> dict[tuple[str, str], dict[str, float | int]]:
    counters = pl.read_parquet(run_dir / "counters.parquet")
    groups = pl.read_parquet(run_dir / "groups.parquet")
    g_agg = groups.group_by(pl.col("cell").cast(pl.String)).agg(
        pl.len().alias("groups"),
        pl.col("rows").sum().alias("rows"),
    )
    sum_cols = [
        c
        for c in (
            "constant_steps",
            "varying_splits",
            "unsplit",
            "recurse",
            "leaf",
            "leaf_adds",
            "partition_row_evals",
            "precompute_row_evals",
        )
        if c in counters.columns
    ]
    c_agg = (
        counters.with_columns(
            pl.col("cell").cast(pl.String),
            pl.col("variant").cast(pl.String),
        )
        .group_by(["cell", "variant"])
        .agg([pl.col(c).sum() for c in sum_cols])
        .join(g_agg, on="cell")
    )
    out: dict[tuple[str, str], dict[str, float | int]] = {}
    for r in c_agg.iter_rows(named=True):
        out[(r["cell"], r["variant"])] = r
    return out


def _ratio_fields(
    pre: dict[str, Any], tr: dict[str, Any], n_trees: int = 500, depth: int = 8
) -> dict[str, float]:
    g_mean = pre["rows"] / pre["groups"]
    gt = g_mean * n_trees
    work_pre = (
        pre["constant_steps"] + pre["varying_splits"] + pre["precompute_row_evals"]
    ) / pre["groups"] + gt
    pre_ratio = work_pre / (gt * depth)

    g_mean_t = tr["rows"] / tr["groups"]
    gt_t = g_mean_t * n_trees
    work_tr = (
        tr["constant_steps"] + tr["varying_splits"] + tr["partition_row_evals"]
    ) / tr["groups"] + gt_t
    trace_ratio = work_tr / (gt_t * depth)
    d_v = tr["partition_row_evals"] / (gt_t * tr["groups"])
    pred_ratio = (d_v + 1.0) / depth
    dev_pct = (trace_ratio - pred_ratio) / pred_ratio * 100.0
    return {
        "precompute_work_ratio": pre_ratio,
        "trace_work_ratio": trace_ratio,
        "predicted_trace_ratio": pred_ratio,
        "d_v": d_v,
        "trace_dev_pct": dev_pct,
    }


def _counter_diff(
    a: dict[tuple[str, str], dict[str, Any]], b: dict[tuple[str, str], dict[str, Any]]
) -> list[str]:
    diffs: list[str] = []
    if set(a.keys()) != set(b.keys()):
        diffs.append(f"key set mismatch: {len(a)} vs {len(b)}")
        return diffs
    for key in sorted(a):
        ra, rb = a[key], b[key]
        for col in sorted(set(ra.keys()) & set(rb.keys())):
            if col in ("cell", "variant"):
                continue
            if ra[col] != rb[col]:
                diffs.append(f"{key} {col}: {ra[col]} != {rb[col]}")
    return diffs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=Path("experiments/data/runs"))
    ap.add_argument("--local-run", type=Path, required=True)
    ap.add_argument("--local-label", type=str, default="local_x86_64")
    ap.add_argument("--local-arch", type=str, choices=("intel", "arm"), default="intel")
    ap.add_argument("--exact-run", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=Path("notes"))
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument(
        "--no-author",
        action="store_true",
        help="Skip reading committed author runs (for CI runners without Git LFS data).",
    )
    args = ap.parse_args()

    runs_dir = args.runs_dir
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    auth_intel_tw: dict[str, dict[str, Any]] = {}
    auth_intel_fw: dict[str, dict[str, Any]] = {}
    auth_arm_tw: dict[str, dict[str, Any]] = {}
    auth_arm_fw: dict[str, dict[str, Any]] = {}
    if not args.no_author:
        # Authors' committed scenario-v1 (Intel merged with retime-r8, Arm)
        auth_df = results.speedups(runs_dir, "scenario-v1", n_boot=args.boot)
        auth_work = results.work(runs_dir, "scenario-v1")
        auth_intel_tw, auth_intel_fw = _index_speedups(auth_df.filter(pl.col("arch") == "intel"))
        auth_arm_tw, auth_arm_fw = _index_speedups(auth_df.filter(pl.col("arch") == "arm"))

        # Write reproduced author markdown tables (Tables 3 and 10)
        (out_dir / "scenario_credit_intel_author.md").write_text(
            tables.scenario_table(auth_df, auth_work, "intel")
        )
        (out_dir / "scenario_credit_arm_author.md").write_text(
            tables.scenario_table(auth_df, auth_work, "arm")
        )

    # Local run (exact_sums=false, camera-ready protocol)
    local_df = results.speedups_one(args.local_run, args.local_arch, n_boot=args.boot)
    local_tw, local_fw = _index_speedups(local_df)

    # Optional exact_sums=true run
    exact_tw: dict[str, dict[str, Any]] = {}
    exact_fw: dict[str, dict[str, Any]] = {}
    if args.exact_run is not None and args.exact_run.exists():
        exact_df = results.speedups_one(args.exact_run, args.local_arch, n_boot=args.boot)
        exact_tw, exact_fw = _index_speedups(exact_df)

    # Exact work-counter identity checks (skipped when --no-author is set)
    w_local = _work_metrics(args.local_run)
    diff_auth_arch: list[str] | None = None
    diff_local_x86: list[str] | None = None
    diff_exact_x86: list[str] | None = None
    if not args.no_author:
        w_auth_x86 = _work_metrics(runs_dir / "scenario-v1-x86_64")
        w_auth_arm = _work_metrics(runs_dir / "scenario-v1-aarch64")
        diff_auth_arch = _counter_diff(w_auth_x86, w_auth_arm)
        diff_local_x86 = _counter_diff(w_local, w_auth_x86)
        if args.exact_run is not None and args.exact_run.exists():
            diff_exact_x86 = _counter_diff(_work_metrics(args.exact_run), w_auth_x86)

    cells_sorted = sorted(
        local_tw.keys(),
        key=lambda c: (results.design(c)["k"], results.design(c)["G"]),
    )

    rows_out: list[dict[str, Any]] = []
    for cell in cells_sorted:
        d = results.design(cell)
        k, g = d["k"], d["G"]
        rf = _ratio_fields(
            w_local[(cell, "all-on")],
            w_local[(cell, "disable_varying_precompute")],
        )
        row: dict[str, Any] = {
            "cell": cell,
            "k": k,
            "G": g,
            "local_tw_us": round(local_tw[cell]["latency_us"], 3),
            "local_fw_us": round(local_fw[cell]["latency_us"], 3),
            "local_speedup": round(local_fw[cell]["speedup"], 3),
            "local_ci_lo": round(local_fw[cell]["lo"], 3),
            "local_ci_hi": round(local_fw[cell]["hi"], 3),
            "precompute_work_ratio": round(rf["precompute_work_ratio"], 6),
            "trace_work_ratio": round(rf["trace_work_ratio"], 6),
            "predicted_trace_ratio": round(rf["predicted_trace_ratio"], 6),
            "d_v": round(rf["d_v"], 6),
            "trace_dev_pct": round(rf["trace_dev_pct"], 3),
        }
        if not args.no_author:
            row.update(
                {
                    "author_intel_tw_us": round(auth_intel_tw[cell]["latency_us"], 3),
                    "author_intel_fw_us": round(auth_intel_fw[cell]["latency_us"], 3),
                    "author_intel_speedup": round(auth_intel_fw[cell]["speedup"], 3),
                    "author_intel_ci_lo": round(auth_intel_fw[cell]["lo"], 3),
                    "author_intel_ci_hi": round(auth_intel_fw[cell]["hi"], 3),
                    "author_arm_tw_us": round(auth_arm_tw[cell]["latency_us"], 3),
                    "author_arm_fw_us": round(auth_arm_fw[cell]["latency_us"], 3),
                    "author_arm_speedup": round(auth_arm_fw[cell]["speedup"], 3),
                    "author_arm_ci_lo": round(auth_arm_fw[cell]["lo"], 3),
                    "author_arm_ci_hi": round(auth_arm_fw[cell]["hi"], 3),
                }
            )
        if cell in exact_tw:
            row["local_exact_tw_us"] = round(exact_tw[cell]["latency_us"], 3)
            row["local_exact_fw_us"] = round(exact_fw[cell]["latency_us"], 3)
            row["local_exact_speedup"] = round(exact_fw[cell]["speedup"], 3)
            row["local_exact_ci_lo"] = round(exact_fw[cell]["lo"], 3)
            row["local_exact_ci_hi"] = round(exact_fw[cell]["hi"], 3)
            row["exact_over_f64_tw_ratio"] = round(
                exact_tw[cell]["latency_us"] / local_tw[cell]["latency_us"], 3
            )
        rows_out.append(row)

    # Falsification bar checks from claim card 2610.03939
    all_16_gt_1 = all(r["local_speedup"] > 1.0 for r in rows_out)
    g_ge_16_gt_1 = all(r["local_speedup"] > 1.0 for r in rows_out if r["G"] >= 16)
    g128_rows = [r for r in rows_out if r["G"] == 128]
    g128_min_speedup = min(r["local_speedup"] for r in g128_rows)
    g128_ge_2x = g128_min_speedup >= 2.0
    monotonic_in_g = True
    for k_val in sorted({r["k"] for r in rows_out}):
        seq = [r["local_speedup"] for r in rows_out if r["k"] == k_val]
        if any(seq[i] >= seq[i + 1] for i in range(len(seq) - 1)):
            monotonic_in_g = False
    g128_trace_devs = [r["trace_dev_pct"] for r in g128_rows]

    local_run_meta = json.loads((args.local_run / "run.json").read_text())
    counter_ok = True if diff_local_x86 is None else len(diff_local_x86) == 0
    summary = {
        "local_run": str(args.local_run),
        "local_label": args.local_label,
        "author_comparison_included": not args.no_author,
        "local_host": local_run_meta.get("host", {}),
        "local_exact_sums": local_run_meta.get("run", {}).get("exact_sums"),
        "counter_identity": {
            "author_x86_vs_author_arm_diffs": (
                len(diff_auth_arch) if diff_auth_arch is not None else None
            ),
            "local_f64_vs_author_x86_diffs": (
                len(diff_local_x86) if diff_local_x86 is not None else None
            ),
            "local_exact_vs_author_x86_diffs": (
                len(diff_exact_x86) if diff_exact_x86 is not None else None
            ),
            "local_exact_diff_sample": (diff_exact_x86 or [])[:8],
        },
        "claim_checks": {
            "beats_full_walk_all_16": all_16_gt_1,
            "beats_full_walk_G_ge_16": g_ge_16_gt_1,
            "monotonic_rising_with_G": monotonic_in_g,
            "g128_min_speedup": g128_min_speedup,
            "g128_all_ge_2x": g128_ge_2x,
            "g128_trace_dev_pct_min": min(g128_trace_devs),
            "g128_trace_dev_pct_max": max(g128_trace_devs),
            "verdict": (
                "SUPPORTED"
                if (all_16_gt_1 and monotonic_in_g and g128_ge_2x and counter_ok)
                else "CHECK_FAILURES"
            ),
        },
        "cells": rows_out,
    }

    csv_path = out_dir / f"{args.local_label}_scenario_v1_comparison.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)

    json_path = out_dir / f"{args.local_label}_scenario_v1_comparison.json"
    json_path.write_text(json.dumps(summary, indent=2) + "\n")

    # Pretty console table
    print("=== COUNTER IDENTITY ===")
    print(json.dumps(summary["counter_identity"], indent=2))
    print("=== CLAIM CHECKS ===")
    print(json.dumps(summary["claim_checks"], indent=2))
    print()
    if args.no_author:
        header = (
            "| k | G | Local TW (us) | Local FW (us) | Local Speedup [95% CI] "
            "| Precompute W/(GTL) | Trace W/(GTL) | Pred (d_v+1)/L | d_v | Dev% |"
        )
        print(header)
        print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for r in rows_out:
            print(
                f"| {r['k']} | {r['G']} | {r['local_tw_us']:.2f} | {r['local_fw_us']:.2f} "
                f"| {r['local_speedup']:.2f}x [{r['local_ci_lo']:.2f}, {r['local_ci_hi']:.2f}] "
                f"| {r['precompute_work_ratio']:.3f} | {r['trace_work_ratio']:.3f} "
                f"| {r['predicted_trace_ratio']:.3f} | {r['d_v']:.2f} "
                f"| +{r['trace_dev_pct']:.2f}% |"
            )
    else:
        header = (
            "| k | G | Local x86 TW (us) | Local x86 FW (us) | Local x86 Speedup [95% CI] "
            "| Author Intel | Author Arm | Precompute W/(GTL) | Trace W/(GTL) "
            "| Pred (d_v+1)/L | d_v | Dev% |"
        )
        print(header)
        print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for r in rows_out:
            print(
                f"| {r['k']} | {r['G']} | {r['local_tw_us']:.2f} | {r['local_fw_us']:.2f} "
                f"| {r['local_speedup']:.2f}x [{r['local_ci_lo']:.2f}, {r['local_ci_hi']:.2f}] "
                f"| {r['author_intel_speedup']:.2f}x | {r['author_arm_speedup']:.2f}x "
                f"| {r['precompute_work_ratio']:.3f} | {r['trace_work_ratio']:.3f} "
                f"| {r['predicted_trace_ratio']:.3f} | {r['d_v']:.2f} "
                f"| +{r['trace_dev_pct']:.2f}% |"
            )
    if "local_exact_speedup" in rows_out[0]:
        print("\n=== EXACT_SUMS=TRUE VS EXACT_SUMS=FALSE (LOCAL x86_64) ===")
        print("| k | G | f64 TW (us) | exact TW (us) | exact/f64 | f64 Speedup | exact Speedup |")
        print("|---:|---:|---:|---:|---:|---:|---:|")
        for r in rows_out:
            print(
                f"| {r['k']} | {r['G']} | {r['local_tw_us']:.2f} | {r['local_exact_tw_us']:.2f} "
                f"| {r['exact_over_f64_tw_ratio']:.2f}x | {r['local_speedup']:.2f}x "
                f"| {r['local_exact_speedup']:.2f}x |"
            )


if __name__ == "__main__":
    main()
