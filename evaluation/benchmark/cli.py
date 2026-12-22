"""Thin `lca-eval bench` CLI dispatcher for Layer-1 hooks, view locks, and 0-100 paper tables."""

import argparse
from pathlib import Path
from typing import Any, Dict, Tuple

from .collateral import collateral_diff
from .drivers import ALLOWED_CLAIM_KINDS, extract_drivers, probe_modeling_reflexivity
from .io_compat import read_json
from .tables import export_benchmark_tables
from .views import lock_ex_ante_record, verify_ex_post_record


def add_bench_subparser(subparsers: argparse._SubParsersAction) -> None:
    p_bench = subparsers.add_parser(
        "bench",
        help="第三层 Benchmark 工具组（主张驱动反算、跨版伴随偏移、事前锁定、事后核验与 0-100 论文出表）",
    )
    bsub = p_bench.add_subparsers(dest="bench_cmd", required=True)

    # 1. drivers
    p_dr = bsub.add_parser("drivers", help="确定性反算主张驱动权重 w_j(c) 与建模/抽样自反探针")
    p_dr.add_argument("prepared_a", type=Path, help="主模型 prepared.json")
    p_dr.add_argument("--prepared-b", type=Path, help="对照模型 prepared.json（用于 abs_delta / rel_delta / ranking）")
    p_dr.add_argument("--claim-kind", choices=ALLOWED_CLAIM_KINDS, default="level")
    p_dr.add_argument("--axis", help="指定 LCIA 指标 UUID（默认取首个指标）")
    p_dr.add_argument("--top-k", type=int, default=10)
    p_dr.add_argument("--reflexivity", action="store_true", help="同时输出传递边方差、双侧流深度与配对漂移探针")

    # 2. collateral-diff
    p_cd = bsub.add_parser("collateral-diff", help="全模型 × 全指标跨版本伴随偏移求差")
    p_cd.add_argument("before_json", type=Path, help="前版本模型指标字典 JSON")
    p_cd.add_argument("after_json", type=Path, help="后版本模型指标字典 JSON")
    p_cd.add_argument("--claimed-model", action="append", help="声明变更的模型 ID（可多次传入）")
    p_cd.add_argument("--claimed-axis", action="append", help="声明变更的指标 UUID（可多次传入）")
    p_cd.add_argument("--threshold", type=float, default=0.05, help="相对偏移阈值（默认 0.05）")

    # 3. lock-ex-ante
    p_lk = bsub.add_parser("lock-ex-ante", help="校验事前裁决与引用存在性，并生成只读 SHA-256 锁")
    p_lk.add_argument("ex_ante", type=Path)
    p_lk.add_argument("--view-manifest", type=Path, required=True)
    p_lk.add_argument("--lock-out", type=Path)

    # 4. verify-ex-post
    p_vp = bsub.add_parser("verify-ex-post", help="核验事后裁决、事前不可变锁、R11 纪律与复算脚本哈希")
    p_vp.add_argument("ex_post", type=Path)
    p_vp.add_argument("--ex-ante", type=Path, required=True)
    p_vp.add_argument("--lock", type=Path, required=True)
    p_vp.add_argument("--view-manifest", type=Path)
    p_vp.add_argument("--scripts-dir", type=Path)
    p_vp.add_argument("--allow-external-countercheck", action="store_true")

    # 5. tabulate
    p_tb = bsub.add_parser("tabulate", help="由已核验的 SQ 裁决清单生成 0-100 论文主表 CSV 与 Markdown")
    p_tb.add_argument("records_manifest", type=Path, help="含 [{method, case_id, sq_id, ex_ante_path, ex_post_path, ...}] 的 JSON")
    p_tb.add_argument("--out", type=Path, required=True, help="表格与摘要输出目录")


def run_bench_command(args: argparse.Namespace) -> Tuple[Dict[str, Any], int]:
    bcmd = args.bench_cmd
    if bcmd == "drivers":
        pa = read_json(args.prepared_a)
        pb = read_json(args.prepared_b) if args.prepared_b else None
        out: Dict[str, Any] = {
            "drivers": extract_drivers(
                pa,
                claim_kind=args.claim_kind,
                axis_id=args.axis,
                prepared_b=pb,
                top_k=args.top_k,
            )
        }
        if args.reflexivity:
            out["reflexivity"] = probe_modeling_reflexivity(pa, prepared_b=pb, axis_id=args.axis)
        return out, 0

    if bcmd == "collateral-diff":
        bef = read_json(args.before_json)
        aft = read_json(args.after_json)
        res = collateral_diff(
            bef,
            aft,
            claimed_models=args.claimed_model,
            claimed_axes=args.claimed_axis,
            rel_threshold=args.threshold,
        )
        return res, 0

    if bcmd == "lock-ex-ante":
        lock = lock_ex_ante_record(
            args.ex_ante,
            view_manifest_path=args.view_manifest,
            lock_path=args.lock_out,
        )
        return lock, 0

    if bcmd == "verify-ex-post":
        res = verify_ex_post_record(
            args.ex_post,
            ex_ante_path=args.ex_ante,
            ex_ante_lock_path=args.lock,
            view_manifest_path=args.view_manifest,
            scripts_dir=args.scripts_dir,
            allow_external_countercheck=args.allow_external_countercheck,
        )
        return res, (0 if res["ok"] else 1)

    if bcmd == "tabulate":
        raw = read_json(args.records_manifest)
        items = raw.get("records", raw) if isinstance(raw, dict) else raw
        tables = export_benchmark_tables(
            items,
            out_dir=args.out,
            base_dir=args.records_manifest.resolve().parent,
        )
        return tables, 0

    raise ValueError(f"unknown bench command: {bcmd}")
