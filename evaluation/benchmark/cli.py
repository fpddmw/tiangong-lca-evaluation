"""Thin `lca-eval bench` CLI dispatcher sharing the exact same Python SDK backend."""

import argparse
from pathlib import Path
from typing import Any, Dict, Tuple

from ..versions import CURRENT_PROTOCOL
from .collateral import collateral_diff
from .drivers import ALLOWED_CLAIM_KINDS, extract_drivers, probe_modeling_reflexivity
from .io_compat import read_json
from .review import (
    ALLOWED_INDEPENDENCE_MODES,
    check_method_evaluation,
    lock_assessment_basis,
    seal_method_evaluation,
    verify_bae_candidate,
    verify_comparison_bundle,
    verify_method_bundle,
    verify_synthesis_bundle,
)
from .tables import tabulate_method_evaluations
from .views import ALLOWED_PROTOCOLS, assemble_method_view, derive_redacted_view, supplement_method_view


def add_bench_subparser(subparsers: argparse._SubParsersAction) -> None:
    p_bench = subparsers.add_parser("bench", help="第三层（Layer 3）方法评价工程底座（匿名接入、依据锁、核验封存、统计出表与 Layer 1 复算）")
    bsub = p_bench.add_subparsers(dest="bench_cmd", required=True)

    p_av = bsub.add_parser("assemble-view", help="核验 L2 原版报告并组装只读匿名视图（映射存于视图外部）")
    p_av.add_argument("l2_report_dir", type=Path)
    p_av.add_argument("--commission", type=Path, required=True)
    p_av.add_argument("--out", type=Path, required=True)
    p_av.add_argument("--mapping-out", type=Path, required=True)
    p_av.add_argument("--case-id")
    p_av.add_argument("--run-id")
    p_av.add_argument("--method-alias")
    p_av.add_argument("--cross-case-key")
    p_av.add_argument(
        "--protocol", choices=ALLOWED_PROTOCOLS,
        help=f"新评测请指定 {CURRENT_PROTOCOL}。省略时沿用委托信息，无版本线索的旧委托按 /1 读取。",
    )
    p_av.add_argument("--redact", action="append", default=[])
    p_av.add_argument("--force", action="store_true")

    p_sv = bsub.add_parser("supplement-view", help="受控处理研究者补查请求并更新视图版次")
    p_sv.add_argument("view_dir", type=Path)
    p_sv.add_argument("--mapping", type=Path, required=True)
    p_sv.add_argument("--out", type=Path, help="新视图目录，保留已锁定的原版")
    p_sv.add_argument("--mapping-out", type=Path)
    p_sv.add_argument("--request-id", required=True)
    p_sv.add_argument("--requests", type=Path, required=True)

    p_rv = bsub.add_parser("redact-view", help="对已有匿名视图执行二次脱敏或重编代号并同步重算全量摘要")
    p_rv.add_argument("view_dir", type=Path)
    p_rv.add_argument("--mapping", type=Path, required=True)
    p_rv.add_argument("--out", type=Path, required=True)
    p_rv.add_argument("--mapping-out", type=Path, required=True)
    p_rv.add_argument("--redact", action="append", default=[])
    p_rv.add_argument("--case-id")
    p_rv.add_argument("--run-id")
    p_rv.add_argument("--method-alias")
    p_rv.add_argument("--force", action="store_true")

    p_lb = bsub.add_parser("lock-basis", help="固化无分数评分依据并生成只读依据锁")
    p_lb.add_argument("work_dir", type=Path)
    p_lb.add_argument("--view-manifest", type=Path, required=True)
    p_lb.add_argument("--basis-version", default="b1")
    p_lb.add_argument("--mode", choices=ALLOWED_INDEPENDENCE_MODES, default="clean_context")
    p_lb.add_argument("--rubric-version", default=None)
    p_lb.add_argument("--rubric-file", type=Path, default=None)
    p_lb.add_argument("--parent-lock", type=Path)
    p_lb.add_argument("--revision-reason")
    p_lb.add_argument("--diff-summary")
    p_lb.add_argument("--affected-aspect", action="append", default=[])
    p_lb.add_argument("--handoff-record", type=Path)
    p_lb.add_argument("--judge-package-out", type=Path)
    p_lb.add_argument("--force", action="store_true")

    p_ck = bsub.add_parser("check", help="检查工作目录（草稿/正式），不回写文件、不代判分数")
    p_ck.add_argument("work_dir", type=Path)
    p_ck.add_argument("--view-dir", type=Path)
    p_ck.add_argument("--formal", action="store_true")

    p_sl = bsub.add_parser("seal", help="按正式标准验证并原子封存不可变版次")
    p_sl.add_argument("work_dir", type=Path)
    p_sl.add_argument("--out", type=Path, required=True)
    p_sl.add_argument("--view-dir", type=Path)
    p_sl.add_argument("--edition-id")
    p_sl.add_argument("--parent-edition", type=Path, help="已封存的同级父版目录")

    p_vf = bsub.add_parser("verify", help="独立回读核验已封存的方法包、比较包、综合包或 BAE 候选")
    p_vf.add_argument("target", type=Path)
    p_vf.add_argument("--kind", choices=("method", "comparison", "synthesis", "bae"), default="method")
    p_vf.add_argument("--base-dir", type=Path)

    p_tb = bsub.add_parser("tabulate", help="逐版独立核验后输出无畸变统计表（拒绝旧版混表）")
    p_tb.add_argument("manifest", type=Path)
    p_tb.add_argument("--out", type=Path, required=True)
    p_tb.add_argument("--force", action="store_true")

    p_dr = bsub.add_parser("drivers", help="确定性反算主张驱动权重 w_j(c) 与自反探针")
    p_dr.add_argument("prepared_a", type=Path)
    p_dr.add_argument("--prepared-b", type=Path)
    p_dr.add_argument("--claim-kind", choices=ALLOWED_CLAIM_KINDS, default="level")
    p_dr.add_argument("--axis")
    p_dr.add_argument("--top-k", type=int, default=10)
    p_dr.add_argument("--reflexivity", action="store_true")

    p_cd = bsub.add_parser("collateral-diff", help="全模型 × 全指标跨版本伴随偏移求差")
    p_cd.add_argument("before_json", type=Path)
    p_cd.add_argument("after_json", type=Path)
    p_cd.add_argument("--claimed-model", action="append")
    p_cd.add_argument("--claimed-axis", action="append")
    p_cd.add_argument("--threshold", type=float, default=0.05)

    p_lk = bsub.add_parser("lock-ex-ante", help="【旧版 v8 / 兼容】事前裁决 SHA-256 锁")
    p_lk.add_argument("ex_ante", type=Path)
    p_lk.add_argument("--view-manifest", type=Path, required=True)
    p_lk.add_argument("--lock-out", type=Path)

    p_vp = bsub.add_parser("verify-ex-post", help="【旧版 v8 / 兼容】事后裁决核验")
    p_vp.add_argument("ex_post", type=Path)
    p_vp.add_argument("--ex-ante", type=Path, required=True)
    p_vp.add_argument("--lock", type=Path, required=True)
    p_vp.add_argument("--view-manifest", type=Path)
    p_vp.add_argument("--scripts-dir", type=Path)
    p_vp.add_argument("--allow-external-countercheck", action="store_true")

    p_lt = bsub.add_parser("legacy-tabulate", help="【显式旧版 v8 只读复现】生成或只读检视旧版 0-1 表")
    p_lt.add_argument("input_json", type=Path)
    p_lt.add_argument("--out", type=Path)
    p_lt.add_argument("--inspect", action="store_true")
    p_lt.add_argument("--force", action="store_true")


def run_bench_command(args: argparse.Namespace) -> Tuple[Dict[str, Any], int]:
    bcmd = args.bench_cmd
    if bcmd == "assemble-view":
        return assemble_method_view(args.l2_report_dir, commission=read_json(args.commission), out_dir=args.out, mapping_out_path=args.mapping_out, case_id=args.case_id, run_id=args.run_id, method_alias=args.method_alias, cross_case_method_key=args.cross_case_key, protocol=args.protocol, identity_tokens=args.redact, force=args.force), 0
    if bcmd == "supplement-view":
        raw = read_json(args.requests)
        return supplement_method_view(args.view_dir, mapping_path=args.mapping, out_dir=args.out, mapping_out_path=args.mapping_out, request_id=args.request_id, requests=raw.get("requests", raw) if isinstance(raw, dict) else raw), 0
    if bcmd == "redact-view":
        return derive_redacted_view(args.view_dir, mapping_path=args.mapping, out_dir=args.out, mapping_out_path=args.mapping_out, extra_identity_tokens=args.redact, case_id=args.case_id, run_id=args.run_id, method_alias=args.method_alias, force=args.force), 0
    if bcmd == "lock-basis":
        return lock_assessment_basis(args.work_dir, view_manifest_path=args.view_manifest, basis_version=args.basis_version, mode=args.mode, rubric_version=args.rubric_version, rubric_path=args.rubric_file, parent_lock_path=args.parent_lock, revision_reason=args.revision_reason, diff_summary=args.diff_summary, affected_aspects=args.affected_aspect, handoff_record=read_json(args.handoff_record) if args.handoff_record else None, judge_package_out=args.judge_package_out, force=args.force), 0
    if bcmd == "check":
        res = check_method_evaluation(args.work_dir, view_dir=args.view_dir, formal=args.formal)
        return res, (0 if res["ok"] else 1)
    if bcmd == "seal":
        return seal_method_evaluation(args.work_dir, out_dir=args.out, view_dir=args.view_dir, edition_id=args.edition_id, parent_edition=args.parent_edition), 0
    if bcmd == "verify":
        fn = {"method": lambda: verify_method_bundle(args.target), "comparison": lambda: verify_comparison_bundle(args.target, base_dir=args.base_dir), "synthesis": lambda: verify_synthesis_bundle(args.target, base_dir=args.base_dir), "bae": lambda: verify_bae_candidate(args.target, base_dir=args.base_dir)}[args.kind]
        res = fn()
        return res, (0 if res["ok"] else 1)
    if bcmd == "tabulate":
        return tabulate_method_evaluations(read_json(args.manifest), out_dir=args.out, base_dir=args.manifest.resolve().parent, force=args.force), 0
    if bcmd == "drivers":
        pa, pb = read_json(args.prepared_a), read_json(args.prepared_b) if args.prepared_b else None
        out: Dict[str, Any] = {"drivers": extract_drivers(pa, claim_kind=args.claim_kind, axis_id=args.axis, prepared_b=pb, top_k=args.top_k)}
        if args.reflexivity:
            out["reflexivity"] = probe_modeling_reflexivity(pa, prepared_b=pb, axis_id=args.axis)
        return out, 0
    if bcmd == "collateral-diff":
        return collateral_diff(read_json(args.before_json), read_json(args.after_json), claimed_models=args.claimed_model, claimed_axes=args.claimed_axis, rel_threshold=args.threshold), 0
    if bcmd == "lock-ex-ante":
        from .legacy_v8 import lock_ex_ante_record
        return lock_ex_ante_record(args.ex_ante, view_manifest_path=args.view_manifest, lock_path=args.lock_out), 0
    if bcmd == "verify-ex-post":
        from .legacy_v8 import verify_ex_post_record
        res = verify_ex_post_record(args.ex_post, ex_ante_path=args.ex_ante, ex_ante_lock_path=args.lock, view_manifest_path=args.view_manifest, scripts_dir=args.scripts_dir, allow_external_countercheck=args.allow_external_countercheck)
        return res, (0 if res["ok"] else 1)
    if bcmd == "legacy-tabulate":
        from .legacy_v8 import export_benchmark_tables, inspect_legacy_v8_table
        if args.inspect:
            return inspect_legacy_v8_table(args.input_json), 0
        if args.out is None:
            raise ValueError("legacy-tabulate requires --out unless --inspect is set")
        raw = read_json(args.input_json)
        return export_benchmark_tables(raw.get("records", raw) if isinstance(raw, dict) else raw, out_dir=args.out, base_dir=args.input_json.resolve().parent, force=args.force), 0
    raise ValueError(f"unknown bench command: {bcmd}")
