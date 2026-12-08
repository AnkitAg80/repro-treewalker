#!/usr/bin/env python3
"""Assemble the TreeWalker Cross-Host Benchmark Kit (`build/`) deterministically
from our committed notes JSONs, raw packed Parquet runs (ours + authors' MIT-licensed
scenario-v1 runs), and the CC BY 4.0 OpenML 42477 credit dataset Parquet mirror.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import polars as pl

REPO_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = REPO_DIR / "build"
DATA_DIR = BUILD_DIR / "data"
RUNS_DIR = REPO_DIR / "experiments" / "data" / "runs"
NOTES_DIR = REPO_DIR / "notes"

EXPECTED_CREDIT_SHA256 = "07d788ff41012cdf03d6b9d7471aaf4d446431f3a0aa960f5ddcda97c9fa37c0"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_summary() -> pl.DataFrame:
    x86 = _load_json(NOTES_DIR / "local_x86_64_scenario_v1_comparison.json")
    arm = _load_json(NOTES_DIR / "arm64_gha_scenario_v1_comparison.json")
    x86_by_cell = {c["cell"]: c for c in x86["cells"]}
    arm_by_cell = {c["cell"]: c for c in arm["cells"]}

    rows: list[dict[str, Any]] = []
    for cell in sorted(x86_by_cell, key=lambda c: (x86_by_cell[c]["k"], x86_by_cell[c]["G"])):
        cx = x86_by_cell[cell]
        ca = arm_by_cell[cell]
        common_work = {
            "cell": cell,
            "k": int(cx["k"]),
            "G": int(cx["G"]),
            "precompute_work_ratio": float(cx["precompute_work_ratio"]),
            "trace_work_ratio": float(cx["trace_work_ratio"]),
            "predicted_trace_ratio": float(cx["predicted_trace_ratio"]),
            "d_v": float(cx["d_v"]),
            "trace_dev_pct": float(cx["trace_dev_pct"]),
        }
        # 4 hosts under exact_sums=False (camera-ready paper protocol)
        rows.extend(
            [
                {
                    "host_id": "author_intel_xeon_8581c",
                    "host_role": "author",
                    "arch": "x86_64",
                    "cpu_model": "Intel Xeon Platinum 8581C (GCE c4-standard-32)",
                    "exact_sums": False,
                    **common_work,
                    "tw_latency_us": float(cx["author_intel_tw_us"]),
                    "fw_latency_us": float(cx["author_intel_fw_us"]),
                    "speedup": float(cx["author_intel_speedup"]),
                    "ci_lo": float(cx["author_intel_ci_lo"]),
                    "ci_hi": float(cx["author_intel_ci_hi"]),
                },
                {
                    "host_id": "author_arm_neoverse_v2",
                    "host_role": "author",
                    "arch": "aarch64",
                    "cpu_model": "Google Axion Neoverse-V2 (GCE c4a-highmem-16)",
                    "exact_sums": False,
                    **common_work,
                    "tw_latency_us": float(cx["author_arm_tw_us"]),
                    "fw_latency_us": float(cx["author_arm_fw_us"]),
                    "speedup": float(cx["author_arm_speedup"]),
                    "ci_lo": float(cx["author_arm_ci_lo"]),
                    "ci_hi": float(cx["author_arm_ci_hi"]),
                },
                {
                    "host_id": "repro_x86_i7_12700h",
                    "host_role": "repro",
                    "arch": "x86_64",
                    "cpu_model": "12th Gen Intel Core i7-12700H (WSL2 Ubuntu 26.04)",
                    "exact_sums": False,
                    **common_work,
                    "tw_latency_us": float(cx["local_tw_us"]),
                    "fw_latency_us": float(cx["local_fw_us"]),
                    "speedup": float(cx["local_speedup"]),
                    "ci_lo": float(cx["local_ci_lo"]),
                    "ci_hi": float(cx["local_ci_hi"]),
                },
                {
                    "host_id": "repro_arm_neoverse_n2",
                    "host_role": "repro",
                    "arch": "aarch64",
                    "cpu_model": "ARM Neoverse-N2 (Azure Cobalt 100, GitHub Actions ubuntu-24.04-arm)",
                    "exact_sums": False,
                    **common_work,
                    "tw_latency_us": float(ca["local_tw_us"]),
                    "fw_latency_us": float(ca["local_fw_us"]),
                    "speedup": float(ca["local_speedup"]),
                    "ci_lo": float(ca["local_ci_lo"]),
                    "ci_hi": float(ca["local_ci_hi"]),
                },
                # 2 repro hosts under exact_sums=True (library v2/v3 default bonus audit)
                {
                    "host_id": "repro_x86_i7_12700h",
                    "host_role": "repro",
                    "arch": "x86_64",
                    "cpu_model": "12th Gen Intel Core i7-12700H (WSL2 Ubuntu 26.04)",
                    "exact_sums": True,
                    **common_work,
                    "tw_latency_us": float(cx["local_exact_tw_us"]),
                    "fw_latency_us": float(cx["local_exact_fw_us"]),
                    "speedup": float(cx["local_exact_speedup"]),
                    "ci_lo": float(cx["local_exact_ci_lo"]),
                    "ci_hi": float(cx["local_exact_ci_hi"]),
                },
                {
                    "host_id": "repro_arm_neoverse_n2",
                    "host_role": "repro",
                    "arch": "aarch64",
                    "cpu_model": "ARM Neoverse-N2 (Azure Cobalt 100, GitHub Actions ubuntu-24.04-arm)",
                    "exact_sums": True,
                    **common_work,
                    "tw_latency_us": float(ca["local_exact_tw_us"]),
                    "fw_latency_us": float(ca["local_exact_fw_us"]),
                    "speedup": float(ca["local_exact_speedup"]),
                    "ci_lo": float(ca["local_exact_ci_lo"]),
                    "ci_hi": float(ca["local_exact_ci_hi"]),
                },
            ]
        )
    return pl.DataFrame(rows)


def _run_specs() -> list[dict[str, Any]]:
    arm_runs = NOTES_DIR / "arm64_artifact" / "experiments" / "data" / "runs"
    return [
        {
            "host_id": "author_intel_xeon_8581c",
            "host_role": "author",
            "arch": "x86_64",
            "cpu_model": "Intel Xeon Platinum 8581C (GCE c4-standard-32)",
            "exact_sums": False,
            "run_dir": RUNS_DIR / "scenario-v1-x86_64",
            "retime_dir": RUNS_DIR / "scenario-v1-retime-r8-x86_64",
            "license": "MIT (Shopify Inc., 2026)",
        },
        {
            "host_id": "author_arm_neoverse_v2",
            "host_role": "author",
            "arch": "aarch64",
            "cpu_model": "Google Axion Neoverse-V2 (GCE c4a-highmem-16)",
            "exact_sums": False,
            "run_dir": RUNS_DIR / "scenario-v1-aarch64",
            "retime_dir": None,
            "license": "MIT (Shopify Inc., 2026)",
        },
        {
            "host_id": "repro_x86_i7_12700h",
            "host_role": "repro",
            "arch": "x86_64",
            "cpu_model": "12th Gen Intel Core i7-12700H (WSL2 Ubuntu 26.04)",
            "exact_sums": False,
            "run_dir": RUNS_DIR / "scenario-v1-repro-x86_64",
            "retime_dir": None,
            "license": "MIT (this reproduction)",
        },
        {
            "host_id": "repro_arm_neoverse_n2",
            "host_role": "repro",
            "arch": "aarch64",
            "cpu_model": "ARM Neoverse-N2 (Azure Cobalt 100, GitHub Actions ubuntu-24.04-arm)",
            "exact_sums": False,
            "run_dir": arm_runs / "scenario-v1-repro-aarch64",
            "retime_dir": None,
            "license": "MIT (this reproduction)",
        },
        {
            "host_id": "repro_x86_i7_12700h",
            "host_role": "repro",
            "arch": "x86_64",
            "cpu_model": "12th Gen Intel Core i7-12700H (WSL2 Ubuntu 26.04)",
            "exact_sums": True,
            "run_dir": RUNS_DIR / "scenario-v1-exact-x86_64",
            "retime_dir": None,
            "license": "MIT (this reproduction)",
        },
        {
            "host_id": "repro_arm_neoverse_n2",
            "host_role": "repro",
            "arch": "aarch64",
            "cpu_model": "ARM Neoverse-N2 (Azure Cobalt 100, GitHub Actions ubuntu-24.04-arm)",
            "exact_sums": True,
            "run_dir": arm_runs / "scenario-v1-exact-aarch64",
            "retime_dir": None,
            "license": "MIT (this reproduction)",
        },
    ]


def build_hosts(specs: list[dict[str, Any]]) -> pl.DataFrame:
    rows = []
    seen = set()
    for s in specs:
        if s["host_id"] in seen:
            continue
        seen.add(s["host_id"])
        rj = _load_json(s["run_dir"] / "run.json")
        h = rj.get("host", {})
        cal = rj.get("timer", {}).get("calibration", {})
        rows.append(
            {
                "host_id": s["host_id"],
                "host_role": s["host_role"],
                "arch": s["arch"],
                "cpu_model": s["cpu_model"],
                "os_kernel": str(h.get("kernel", "")),
                "rustc": str(h.get("rustc", "")),
                "rustflags": str(h.get("rustflags", "")),
                "smt_active": str(h.get("smt_active", "")),
                "pinned_cpus": ",".join(str(x) for x in (h.get("pinned_cpus") or [])),
                "timer_counter": str(cal.get("counter", "")),
                "timer_hz": float(cal.get("hz", 0.0)),
                "source_commit": str(rj.get("source", {}).get("commit", "")),
                "license": s["license"],
            }
        )
    return pl.DataFrame(rows)


def build_counters(specs: list[dict[str, Any]]) -> pl.DataFrame:
    frames = []
    for s in specs:
        df = pl.read_parquet(s["run_dir"] / "counters.parquet")
        # Cast dictionary/categorical cols to plain String for portable HF datasets loading
        cast_exprs = [
            pl.col(c).cast(pl.String)
            for c, dt in df.schema.items()
            if dt in (pl.Categorical, pl.Enum)
        ]
        if cast_exprs:
            df = df.with_columns(cast_exprs)
        df = df.with_columns(
            pl.lit(s["host_id"]).alias("host_id"),
            pl.lit(s["arch"]).alias("arch"),
            pl.lit(bool(s["exact_sums"])).alias("exact_sums"),
        )
        frames.append(df)
    return pl.concat(frames, how="vertical_relaxed")


def build_samples(specs: list[dict[str, Any]]) -> pl.DataFrame:
    """Concatenate raw timing samples for exact_sums=False across all 4 hosts."""
    frames = []
    for s in specs:
        if s["exact_sums"]:
            continue
        rj = _load_json(s["run_dir"] / "run.json")
        hz = float(rj["timer"]["calibration"]["hz"])
        df = pl.read_parquet(s["run_dir"] / "samples.parquet")
        # If the author run has a retime run, replace the retimed cell(s) as paper tables do
        if s["retime_dir"] is not None and (s["retime_dir"] / "samples.parquet").exists():
            rt_df = pl.read_parquet(s["retime_dir"] / "samples.parquet")
            rt_cells = rt_df["cell"].cast(pl.String).unique().to_list()
            df = pl.concat(
                [df.filter(~pl.col("cell").cast(pl.String).is_in(rt_cells)), rt_df],
                how="vertical_relaxed",
            )
        cast_exprs = [
            pl.col(c).cast(pl.String)
            for c, dt in df.schema.items()
            if dt in (pl.Categorical, pl.Enum)
        ]
        if cast_exprs:
            df = df.with_columns(cast_exprs)
        df = df.with_columns(
            pl.lit(s["host_id"]).alias("host_id"),
            pl.lit(s["arch"]).alias("arch"),
            pl.lit(hz).alias("timer_hz"),
        )
        frames.append(df)
    sort_cols = [c for c in ("host_id", "cell", "method", "variant", "round", "batch") if c in frames[0].columns]
    return pl.concat(frames, how="vertical_relaxed").sort(sort_cols)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    specs = _run_specs()

    summary_df = build_summary()
    hosts_df = build_hosts(specs)
    counters_df = build_counters(specs)
    samples_df = build_samples(specs)

    summary_p = DATA_DIR / "summary.parquet"
    hosts_p = DATA_DIR / "hosts.parquet"
    counters_p = DATA_DIR / "counters.parquet"
    samples_p = DATA_DIR / "samples.parquet"
    credit_p = DATA_DIR / "credit_openml_42477.parquet"

    summary_df.write_parquet(summary_p, compression="zstd", compression_level=9)
    hosts_df.write_parquet(hosts_p, compression="zstd", compression_level=9)
    counters_df.write_parquet(counters_p, compression="zstd", compression_level=9)
    samples_df.write_parquet(samples_p, compression="zstd", compression_level=9)

    # Copy verified OpenML 42477 Parquet mirror (CC BY 4.0)
    raw_credit = REPO_DIR / "experiments" / "data" / "raw" / "dataset_42477.pq"
    if not raw_credit.exists():
        raw_credit = Path("/home/ankit/treewalker/experiments/data/raw/dataset_42477.pq")
    shutil.copyfile(raw_credit, credit_p)
    got_sha = _sha256(credit_p)
    assert got_sha == EXPECTED_CREDIT_SHA256, f"Credit SHA mismatch: {got_sha}"

    # Write machine-readable schema.json
    configs_meta: dict[str, Any] = {}
    for cfg_name, path, df, desc, lic in [
        (
            "summary",
            summary_p,
            summary_df,
            "Per-(host, exact_sums, k, G) nested-median latencies, speedups, 95% bootstrap CIs, and deterministic work ratios across all 4 hosts.",
            "MIT",
        ),
        (
            "hosts",
            hosts_p,
            hosts_df,
            "Hardware, kernel, compiler, and timer metadata for all 4 benchmarked hosts.",
            "MIT",
        ),
        (
            "counters",
            counters_p,
            counters_df,
            "Raw per-group deterministic TreeWalker work counters (15 integer columns x 16 cells x 2 evaluators) across all 4 hosts (exact_sums=False) plus 2 hosts (exact_sums=True).",
            "MIT",
        ),
        (
            "samples",
            samples_p,
            samples_df,
            "Raw per-group paired A-B-B-A timing samples (ticks and timer_hz; latency_us = ticks / timer_hz * 1e6) across all 4 hosts (exact_sums=False, camera-ready protocol).",
            "MIT",
        ),
        (
            "credit_dataset",
            credit_p,
            pl.read_parquet(credit_p),
            "Exact OpenML 42477 Parquet mirror of UCI Default of Credit Card Clients (Yeh & Lien, 2009; 30,000 rows x 25 columns), provided because OpenML's legacy ARFF URL returns HTTP 404.",
            "CC BY 4.0 (UCI ML Repository DOI 10.24432/C55S3H; listed CC0 on OpenML 42477)",
        ),
    ]:
        configs_meta[cfg_name] = {
            "file": f"data/{path.name}",
            "rows": df.height,
            "bytes": path.stat().st_size,
            "sha256": _sha256(path),
            "license": lic,
            "description": desc,
            "columns": {col: str(dtype) for col, dtype in df.schema.items()},
        }

    schema_doc = {
        "name": "treewalker-cross-host-benchmark-kit",
        "version": "1.0.0",
        "paper": "arXiv:2610.03939v2",
        "upstream_repo": "https://github.com/Shopify/treewalker",
        "upstream_tag": "neurips2026-final",
        "upstream_commit": "e7fdd9c6c422b91c80c64fdb4d02f1ed04abdb83",
        "configs": configs_meta,
    }
    (BUILD_DIR / "schema.json").write_text(json.dumps(schema_doc, indent=2) + "\n", encoding="utf-8")

    total_bytes = sum(c["bytes"] for c in configs_meta.values())
    print(f"Built kit in {BUILD_DIR} ({total_bytes / 1e6:.2f} MB across {len(configs_meta)} configs):")
    for k, v in configs_meta.items():
        print(f"  {k:<16} {v['rows']:>10,} rows  {v['bytes']/1e6:>6.2f} MB  sha256={v['sha256'][:12]}")


if __name__ == "__main__":
    main()
