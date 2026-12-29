"""Clean 10-command CLI for the v7 LCA Data Quality Evaluation & Decision-Chain Workbench.

Commands:
  intake    - Receive a frozen production release (--company) or local dataset folder (--dir)
  baseline  - Run deterministic matrix re-solve, TIDAS check, and delivery denominator audit
  calc      - Run any pure LCA mathematical or international/national standard calculator
  read      - Read authorized evidence locators or search/expand/diff isolated history
  check     - Validate evaluation.json (v7 6-aspect × standards + declared_claims) and/or decisions.json
  report    - Render the 3-book publication-grade HTML/Markdown/CSV/SVG report suite
  verify    - Independently parse and verify a sealed report directory against raw records
  diff      - Compare two frozen study versions (versions, evidence, model deltas, 6 aspects, standards, backlog, claims)
  archive   - Read-only inspection of any v7 study or legacy v6/v5 archive
  standards - List authoritative international/national standard editions, 6 aspects, and pure calculators
"""

import argparse
import json
import os
import sys
from difflib import unified_diff
from pathlib import Path

from .analysis import CALCULATORS, COMPAT_CALCULATORS, calculator
from .audit_check import check_evaluation
from .baseline import run_baseline
from .decisions import check_decisions, open_history
from .diff import compare_studies
from .intake import intake_directory, intake_release
from .locators import encode, read_json
from .sdk import open_study
from .standards_eval import ASPECTS_META, ROOT_CAUSES, load_standards_registry
from .store import StudyStore, archive_view
from .versions import EVALUATOR_VERSION


def _emit(obj):
    print(encode(obj).decode("utf-8"), end="")


def main(argv=None):
    os.umask(0o077)
    parser = argparse.ArgumentParser(prog="lca-eval", description=f"LCA 数据质量评测与决策链工作台 (v{EVALUATOR_VERSION})")
    parser.add_argument(
        "--base",
        type=Path,
        help="可选：自定义 studies 存储目录（优先级：--base > 环境变量 TIANGONG_LCA_STUDIES_DIR > .env > .local/studies）",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # 1. intake
    p_in = sub.add_parser("intake", help="接收生产侧冻结版本 (--company) 或本地人工数据包 (--dir)")
    src_grp = p_in.add_mutually_exclusive_group(required=True)
    src_grp.add_argument("--company", help="企业名称或项目代号（读取 .release-index）")
    src_grp.add_argument("--dir", type=Path, help="本地冻结 LCA 数据包目录（人/第三方通用）")
    p_in.add_argument("--version", help="指定生产版本（如 v2）")
    p_in.add_argument("--study", help="自定义研究代号")
    p_in.add_argument("--title", help="自定义评测标题（--dir 模式）")
    p_in.add_argument(
        "--projects",
        type=Path,
        help="生产仓 projects 目录（优先级：--projects > 环境变量 TIANGONG_LCA_PROJECTS_DIR > .env > 相邻仓自动发现）",
    )
    p_in.add_argument("--no-history", action="store_true", help="接收时跳过历史轨迹包")

    # 2. baseline
    p_base = sub.add_parser("baseline", help="运行确定性基准审计（原生矩阵复算、TIDAS 核查与交付分母）")
    p_base.add_argument("study")

    # 3. calc
    p_calc = sub.add_parser("calc", help="独立运行纯 LCA 数学或国际/国家标准算子")
    p_calc.add_argument("tool", choices=sorted(CALCULATORS))
    p_calc.add_argument("input", type=Path)

    # 4. read
    p_read = sub.add_parser("read", help="安全读取原件定位或检索/展开/比对工作历史")
    p_read.add_argument("study")
    p_read.add_argument("refs", nargs="*", help="原件定位（如 meter#L4）或历史定位（如 t1.e5）")
    mode = p_read.add_mutually_exclusive_group()
    mode.add_argument("--overview", action="store_true", help="查看历史档案概览")
    mode.add_argument("--search", metavar="TEXT", help="全文检索获准历史")
    mode.add_argument("--around", metavar="REF", help="原地展开某条历史事件的前后文")
    mode.add_argument("--diff", nargs=2, metavar=("BEFORE", "AFTER"), help="比对两处原件/历史片段差异")
    p_read.add_argument("--session")
    p_read.add_argument("--label")
    p_read.add_argument("--kind")
    p_read.add_argument("--actor", help="按事件角色/主体过滤（如 human、user、assistant、工程师）")
    p_read.add_argument("--human", action="store_true", help="只列出从最早起点起的人类/用户介入事件 (Human-in-the-Loop)")
    p_read.add_argument("--call")
    p_read.add_argument("--turn")
    p_read.add_argument("--radius", type=int, default=3)
    p_read.add_argument("--limit", type=int, default=50)
    p_read.add_argument("--offset", type=int, default=0)
    p_read.add_argument("--changes", action="store_true", help="与 --overview 同用时展开完整文件变更明细")

    # 5. check
    p_chk = sub.add_parser("check", help="校验评测底稿 (evaluation.json) 与/或决策链 (decisions.json)")
    p_chk.add_argument("study")
    p_chk.add_argument("--eval", dest="eval_file", type=Path, help="指定 evaluation.json（默认读取已保存版本）")
    p_chk.add_argument("--decisions", dest="dec_file", type=Path, help="指定 decisions.json（默认读取已保存版本）")
    p_chk.add_argument("--save", action="store_true", help="校验无硬错误时保存版本快照")

    # 6. report
    p_rep = sub.add_parser("report", help="生成行业级 3 册离线评测报告（HTML + Markdown + CSV + SVG）")
    p_rep.add_argument("study")
    p_rep.add_argument("--eval", dest="eval_file", type=Path, help="可选：使用指定 evaluation.json")
    p_rep.add_argument("--decisions", dest="dec_file", type=Path, help="可选：使用指定 decisions.json")
    p_rep.add_argument("--out", dest="out_dir", type=Path, help="可选：自定义输出目录")

    # 7. verify
    p_ver = sub.add_parser("verify", help="独立反向回读核验离线报告的一致性、硬不变量与完整性")
    p_ver.add_argument("report_dir", type=Path)

    # 8. diff
    p_diff = sub.add_parser("diff", help="对照两个冻结版本的研究数据、六方面画像、标准分、整改清单与主张变化")
    p_diff.add_argument("before")
    p_diff.add_argument("after")

    # 9. archive
    p_arc = sub.add_parser("archive", help="只读查看任意 v7 研究或旧版 v6/v5 历史归档")
    p_arc.add_argument("study")

    # 10. standards
    sub.add_parser("standards", help="列出内置国际/国家标准注册表、六方面框架与全部纯计算算子")

    # 11. bench (v8 Layer-3 thin CLI)
    from .benchmark.cli import add_bench_subparser, run_bench_command

    add_bench_subparser(sub)

    args = parser.parse_args(argv)
    cmd = args.cmd
    base = args.base

    if cmd == "bench":
        out, rc = run_bench_command(args)
        _emit(out)
        return rc

    if cmd == "standards":
        _emit(
            dict(
                evaluator_version=EVALUATOR_VERSION,
                aspects=ASPECTS_META,
                root_causes=sorted(ROOT_CAUSES),
                standards=load_standards_registry(),
                primary_calculators={
                    k: dict(title=t, group=g)
                    for k, (_, t, g) in sorted(CALCULATORS.items())
                    if k not in COMPAT_CALCULATORS
                },
                compat_calculators={
                    k: dict(title=t, group=g, prefer=COMPAT_CALCULATORS[k])
                    for k, (_, t, g) in sorted(CALCULATORS.items())
                    if k in COMPAT_CALCULATORS
                },
                calculators={k: dict(title=t, group=g) for k, (_, t, g) in sorted(CALCULATORS.items())},
            )
        )
        return 0

    if cmd == "intake":
        if args.company:
            out = intake_release(
                args.company,
                version=args.version,
                study=args.study,
                projects=args.projects,
                base=base,
                include_history=not args.no_history,
            )
        else:
            out = intake_directory(
                args.dir,
                study=args.study,
                title=args.title,
                base=base,
                include_history=not args.no_history,
            )
        _emit(
            dict(
                schema=out["schema"],
                evaluator_version=out["evaluator_version"],
                id=out["id"],
                source_mode=out["source_mode"],
                branch=out["branch"],
                boundary=out["boundary"],
                indicators=out["indicators"],
                company=out["company"],
                version=out["version"],
                products=[p["id"] for p in out["products"]],
                declared_claims=out["declared_claims"],
                models=len(out["models"]),
                documents=len(out["documents"]),
                deferred=len(out["deferred"]),
                has_history=out["has_history"],
            )
        )
        return 0

    if cmd == "baseline":
        store = StudyStore(args.study, base=base)
        b = run_baseline(store)
        _emit(dict(study_id=b["study_id"], products=b["products"], summary=b["summary"], model_failures=b["model_failures"]))
        return 0

    if cmd == "calc":
        fn, title, group = calculator(args.tool)
        _emit(dict(tool=args.tool, title=title, group=group, result=fn(read_json(args.input))))
        return 0

    if cmd == "archive":
        _emit(archive_view(args.study, base=base))
        return 0

    if cmd == "diff":
        _emit(compare_studies(args.before, args.after, base=base))
        return 0

    if cmd == "verify":
        from .reporting.verify import verify_report

        res = verify_report(args.report_dir)
        _emit(res)
        return 0 if res.get("ok") is True else 1

    store = StudyStore(args.study, base=base)
    if cmd == "read":
        intake = store.load_intake()
        hist = open_history(store, intake=intake)
        if args.overview:
            _emit(
                dict(has_history=False, documents=sorted(intake["documents"]))
                if hist is None
                else hist.overview(include_changes=args.changes)
            )
            return 0
        if args.around:
            if hist is None:
                raise ValueError("study has no history packet")
            _emit(hist.around(args.around, radius=args.radius))
            return 0
        if args.diff:
            a_ref, b_ref = args.diff
            if not (1 <= args.limit <= 500):
                raise ValueError("invalid diff limit (must be 1..500)")
            if hist is not None and not (a_ref.startswith(("baseline#", "native#", "script:")) or b_ref.startswith(("baseline#", "native#", "script:"))):
                _emit(hist.diff(a_ref, b_ref, limit=args.limit))
            else:
                from .decisions import MAX_DIFF_BYTES, TEXT_EXTS, _decode_text
                from .frozen import checked, require
                from .locators import safe_resolve

                wb = open_study(args.study, base=base)
                docs = intake.get("documents", {})

                def any_lines(r):
                    if "#" not in r and r in docs:
                        doc = docs[r]
                        fp = safe_resolve(store.evidence_dir, doc["file"])
                        require(fp.suffix.lower() in TEXT_EXTS, f"non-text document {r}")
                        require(doc.get("bytes", 0) <= MAX_DIFF_BYTES and fp.stat().st_size <= MAX_DIFF_BYTES, f"document {r} exceeds diff size cap")
                        raw = checked(fp, doc["sha256"]) if doc.get("sha256") else fp.read_bytes()
                        return _decode_text(raw).splitlines()
                    v = wb.read(r)
                    return v.splitlines() if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=2).splitlines()

                lines = list(unified_diff(any_lines(a_ref), any_lines(b_ref), a_ref, b_ref, n=2, lineterm=""))
                _emit(dict(before=a_ref, after=b_ref, total=len(lines), diff=lines[: args.limit]))
            return 0
        if args.search is not None or args.human or any(getattr(args, f) for f in ("session", "label", "kind", "actor", "call", "turn")):
            if hist is None:
                raise ValueError("study has no history packet")
            _emit(
                hist.search(
                    args.search or "",
                    session=args.session,
                    label=args.label,
                    kind=args.kind,
                    actor=args.actor,
                    human_only=args.human,
                    call=args.call,
                    turn=args.turn,
                    offset=args.offset,
                    limit=args.limit,
                )
            )
            return 0
        if not args.refs:
            _emit(dict(documents=intake["documents"], has_history=hist is not None))
            return 0
        wb = open_study(args.study, base=base)
        out = {ref: wb.read(ref) for ref in args.refs}
        _emit(out)
        return 0

    if cmd == "check":
        explicit_only = bool(args.eval_file or args.dec_file)
        ev_doc = read_json(args.eval_file) if args.eval_file else (None if explicit_only else store.load_evaluation())
        dec_doc = read_json(args.dec_file) if args.dec_file else (None if explicit_only else store.load_decisions())
        if ev_doc is None and dec_doc is None:
            raise ValueError("provide --eval and/or --decisions (or save them first)")
        res = dict(study_id=store.id)
        blocked = False
        if ev_doc is not None:
            ev_res = check_evaluation(store, ev_doc)
            res["evaluation"] = ev_res
            if ev_res["status"] == "blocked":
                blocked = True
            elif args.save and store.load_evaluation() != ev_doc:
                res["saved_evaluation"] = store.save_evaluation(ev_doc)
        if dec_doc is not None:
            dec_res = check_decisions(store, dec_doc)
            res["decisions"] = dec_res
            if dec_res["status"] == "blocked":
                blocked = True
            elif args.save and store.load_decisions() != dec_doc:
                res["saved_decisions"] = store.save_decisions(dec_doc)
        _emit(res)
        return 1 if blocked else 0

    if cmd == "report":
        from .reporting.build import render_report

        ev_doc = read_json(args.eval_file) if args.eval_file else store.load_evaluation()
        dec_doc = read_json(args.dec_file) if args.dec_file else store.load_decisions()
        _emit(render_report(store, evaluation=ev_doc, decisions=dec_doc, out_dir=args.out_dir))
        return 0

    raise ValueError(f"unknown command {cmd}")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, IndexError, TypeError, OSError, ArithmeticError) as exc:
        sys.exit(f"lca-eval: {type(exc).__name__}: {exc}")
