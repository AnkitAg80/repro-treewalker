#!/usr/bin/env python3
"""Standalone verifier for the TreeWalker Cross-Host Benchmark Kit.

Supports two workflows:
  1. Audit the kit itself (4 built-in hosts + credit dataset mirror):
       python build/verify_host.py --kit build

  2. Verify and score a NEW host's packed `scenario-v1` run against the kit's
     deterministic 4-host reference counters and falsification bars:
       python build/verify_host.py --kit build \
           --run-dir experiments/data/runs/scenario-v1-repro-x86_64 \
           --host-id my_host
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import polars as pl

COUNTER_COLS = [
    "counters_version",
    "constant_steps",
    "varying_splits",
    "unsplit_skips",
    "recursive_calls",
    "leaf_hits",
    "leaf_adds",
    "partition_row_evals",
    "scan_row_evals",
    "scan_compares",
    "scan_missing_checks",
    "precompute_row_evals",
    "precompute_sort_compares",
    "precompute_sweep_compares",
    "precompute_mask_writes",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _agg_counters(df: pl.DataFrame) -> pl.DataFrame:
    cols = [c for c in COUNTER_COLS if c in df.columns]
    return (
        df.with_columns(pl.col("cell").cast(pl.String), pl.col("variant").cast(pl.String))
        .group_by(["cell", "variant"])
        .agg([pl.col(c).sum() for c in cols])
        .sort(["cell", "variant"])
    )


def verify_kit(kit_dir: Path) -> dict[str, Any]:
    schema = json.loads((kit_dir / "schema.json").read_text(encoding="utf-8"))
    print(f"=== Verifying Kit: {schema['name']} v{schema['version']} ({schema['paper']}) ===")

    # 1. File integrity (SHA-256 + row count)
    for cfg_name, meta in schema["configs"].items():
        p = kit_dir / meta["file"]
        assert p.exists(), f"Missing {p}"
        got_sha = _sha256(p)
        assert got_sha == meta["sha256"], f"SHA-256 mismatch for {cfg_name}"
        n_rows = pl.read_parquet(p).height
        assert n_rows == meta["rows"], f"Row count mismatch for {cfg_name}: {n_rows} != {meta['rows']}"
        print(f"  [OK] {cfg_name:<15} {n_rows:>10,} rows  sha256={got_sha[:12]}  ({meta['license']})")

    # 2. 4-host exact integer counter identity (exact_sums=False)
    counters = pl.read_parquet(kit_dir / "data" / "counters.parquet")
    f64_counters = counters.filter(~pl.col("exact_sums"))
    hosts = sorted(f64_counters["host_id"].unique().to_list())
    ref_host = hosts[0]
    ref_agg = _agg_counters(f64_counters.filter(pl.col("host_id") == ref_host))
    for h in hosts[1:]:
        h_agg = _agg_counters(f64_counters.filter(pl.col("host_id") == h))
        assert ref_agg.equals(h_agg), f"Counter mismatch between {ref_host} and {h}"
    print(
        f"  [OK] 4-host deterministic counter identity: 0 integer diffs across "
        f"{len(hosts)} hosts x {len(COUNTER_COLS)} columns x {ref_agg.height} cell-variants"
    )

    # 3. Falsification bar checks on every host in summary.parquet (exact_sums=False)
    summary = pl.read_parquet(kit_dir / "data" / "summary.parquet").filter(~pl.col("exact_sums"))
    verdicts: dict[str, dict[str, Any]] = {}
    for h in hosts:
        sub = summary.filter(pl.col("host_id") == h).sort(["k", "G"])
        all_gt_1 = bool((sub["speedup"] > 1.0).all())
        g128 = sub.filter(pl.col("G") == 128)
        min_g128 = float(g128["speedup"].min())
        monotonic = True
        for k_val in (1, 2, 4, 8):
            seq = sub.filter(pl.col("k") == k_val)["speedup"].to_list()
            if any(seq[i] >= seq[i + 1] for i in range(len(seq) - 1)):
                monotonic = False
        max_dev = float(g128["trace_dev_pct"].max())
        min_dev = float(g128["trace_dev_pct"].min())
        passed = all_gt_1 and monotonic and min_g128 >= 2.0
        verdicts[h] = {
            "all_16_gt_1x": all_gt_1,
            "monotonic_in_G": monotonic,
            "g128_min_speedup": round(min_g128, 3),
            "g128_speedups": [round(x, 2) for x in g128["speedup"].to_list()],
            "g128_trace_dev_pct": [round(min_dev, 2), round(max_dev, 2)],
            "verdict": "VERIFIED" if passed else "FAILED",
        }
        sp = " / ".join(f"{x:.2f}x" for x in verdicts[h]["g128_speedups"])
        print(f"  [OK] {h:<26} G=128: {sp} | min={min_g128:.2f}x (>=2x) | verdict={verdicts[h]['verdict']}")
        assert passed, f"Host {h} failed claim checks"

    return {"hosts": hosts, "verdicts": verdicts, "counter_diffs": 0}


def verify_new_host(kit_dir: Path, run_dir: Path, host_id: str) -> dict[str, Any]:
    """Compare a newly benchmarked packed `scenario-v1` run directory against the kit."""
    print(f"\n=== Verifying New Host '{host_id}' from {run_dir} ===")
    kit_counters = pl.read_parquet(kit_dir / "data" / "counters.parquet").filter(
        (~pl.col("exact_sums")) & (pl.col("host_id") == "author_intel_xeon_8581c")
    )
    ref_agg = _agg_counters(kit_counters)
    new_agg = _agg_counters(pl.read_parquet(run_dir / "counters.parquet"))
    counter_match = ref_agg.equals(new_agg)
    print(f"  Deterministic counter identity vs kit reference (15 cols x 32 cell-variants): {counter_match}")
    if not counter_match:
        raise SystemExit("FAIL: deterministic work counters do not match kit reference!")

    # Compute per-cell median-of-block-medians latency and speedup directly from samples.parquet
    run_meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    hz = float(run_meta["timer"]["calibration"]["hz"])
    samples = pl.read_parquet(run_dir / "samples.parquet").filter(pl.col("process") == 0)
    block_med = (
        samples.with_columns(
            pl.col("cell").cast(pl.String),
            pl.col("method").cast(pl.String),
            pl.col("variant").cast(pl.String),
            (pl.col("ticks").cast(pl.Float64) / hz * 1e6).alias("us"),
        )
        .group_by(["cell", "method", "variant", "block"])
        .agg(pl.col("us").median().alias("block_med_us"))
        .group_by(["cell", "method", "variant"])
        .agg(pl.col("block_med_us").median().alias("latency_us"))
    )
    tw = {
        r["cell"]: r["latency_us"]
        for r in block_med.filter(
            (pl.col("method") == "treewalker") & (pl.col("variant") == "all-on")
        ).iter_rows(named=True)
    }
    fw = {
        r["cell"]: r["latency_us"]
        for r in block_med.filter(pl.col("method") == "treewalker_fullwalk").iter_rows(named=True)
    }
    assert len(tw) == 16 and len(fw) == 16, f"Expected 16 cells, got tw={len(tw)}, fw={len(fw)}"

    cells_out = []
    for cell in sorted(tw):
        # Parse k and G from scenario_credit/lightgbm/whatif-v1-kK-GG
        tag = cell.rsplit("/", 1)[1]
        k_part, g_part = tag.split("-k", 1)[1].split("-G", 1)
        k_val, g_val = int(k_part), int(g_part)
        sp = fw[cell] / tw[cell]
        cells_out.append({"cell": cell, "k": k_val, "G": g_val, "tw_us": round(tw[cell], 2), "fw_us": round(fw[cell], 2), "speedup": round(sp, 2)})
    cells_out.sort(key=lambda r: (r["k"], r["G"]))

    g128 = [r for r in cells_out if r["G"] == 128]
    all_gt_1 = all(r["speedup"] > 1.0 for r in cells_out)
    min_g128 = min(r["speedup"] for r in g128)
    monotonic = all(
        [r["speedup"] for r in cells_out if r["k"] == kv]
        == sorted([r["speedup"] for r in cells_out if r["k"] == kv])
        for kv in (1, 2, 4, 8)
    )
    verdict = "VERIFIED" if (counter_match and all_gt_1 and monotonic and min_g128 >= 2.0) else "FAILED"
    sp_str = " / ".join(f"{r['speedup']:.2f}x" for r in g128)
    print(f"  Host '{host_id}' G=128 speedups (k=1/2/4/8): {sp_str} | all_16>1x={all_gt_1} | monotonic={monotonic} | verdict={verdict}")
    return {"host_id": host_id, "counter_match": counter_match, "verdict": verdict, "cells": cells_out}


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify the TreeWalker Cross-Host Benchmark Kit or a new host run.")
    ap.add_argument("--kit", type=Path, default=Path(__file__).resolve().parent)
    ap.add_argument("--run-dir", type=Path, default=None, help="Optional packed scenario-v1 run directory for a new host.")
    ap.add_argument("--host-id", type=str, default="custom_host")
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args()

    res = verify_kit(args.kit)
    if args.run_dir is not None:
        res["new_host"] = verify_new_host(args.kit, args.run_dir, args.host_id)
    if args.out_json is not None:
        args.out_json.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
