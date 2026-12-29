"""Shared synthetic input builder. No ratings, verdict prompts, or expected discoveries."""

import secrets
import subprocess
import sys
from pathlib import Path
from typing import Tuple

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evaluation.baseline import run_baseline
from evaluation.benchmark.io_compat import read_json, write_json
from evaluation.benchmark.review import BENCHMARK_PROTOCOL, BENCHMARK_PROTOCOL_V2, RUBRIC_VERSION_V2
from evaluation.intake import intake_directory
from evaluation.reporting.build import render_report
from evaluation.store import StudyStore
from examples.cradle_to_grave_demo import _build_evaluation_and_decisions, _build_local_directory_package


def _build_synthetic_l2_report(
    root: Path, *, company: str = "AcmeSecretCeramicsCo", study_id: str = "acme-secret-study-v1",
    include_decisions: bool = True, include_history: bool = True, extra_identity_marker: str = "TEAM_PHOENIX_SECRET",
    card_scope: str | None = None, equipment_limit: int | None = None,
) -> Tuple[Path, Path]:
    pkg = _build_local_directory_package(root / f"src_{study_id}")
    if not include_history:
        if include_decisions:
            raise ValueError("the fixture's decisions reference the withheld history")
        for name in ("modeling_log_v1.md", "modeling_log_v2.md", "events.jsonl"):
            (pkg / "history" / name).unlink()
    man = read_json(pkg / "manifest.json")
    man.update({"company": company, "title": f"{company} 合成评测包 ({extra_identity_marker})", "indicators": ["GWP100"]})
    if card_scope:
        # Two released documents. The frozen company-wide declaration stays identical.
        claim = next(c for c in man["declared_claims"] if c["id"] == "cl-cmp-al-zta")
        claim["source_ref"] = "enterprise_release#L2"
        (pkg / "docs/enterprise_release.md").write_text(
            f"# 企业产品碳足迹公报 · 2025-Q1\n{claim['claim_text']}。\n", encoding="utf-8"
        )
        (pkg / "docs/product_sheet.md").write_text(
            "# AL2O3-95 产品数据卡 · 2025-Q1 · 可单独分发\n"
            "本期 GWP100 单件列示值（kg CO2e）为 AL2O3-95 12.50，ZTA-80 14.00。\n"
            "共用电炉按两条产线 120 与 180 小时分配。\n"
            f"适用范围　{card_scope}\n", encoding="utf-8"
        )
    write_json(pkg / "manifest.json", man)
    equipment = pkg / "docs" / "unreferenced_equipment_log.csv"
    if equipment_limit is None:
        equipment.write_text(f"site,line,rated_kw,max_hours\n{company},AL2O3-95,80.0,500.0\n", encoding="utf-8")
    else:
        equipment.write_text(
            "period,site,kiln,product,unit,scope,certified_low,certified_high\n"
            f"2025-Q1,{company},1,AL2O3-95,kWh,full_batch_load_bound,350,{equipment_limit}\n",
            encoding="utf-8",
        )
    if extra_identity_marker:
        (pkg / "docs" / "process_spec.md").write_text((pkg / "docs" / "process_spec.md").read_text(encoding="utf-8") + f"\n参考链接：https://internal.{extra_identity_marker.lower()}.example/spec#{extra_identity_marker}\n", encoding="utf-8")

    studies_base = root / "studies"
    intake_directory(pkg, study=study_id, base=studies_base)
    store = StudyStore(study_id, base=studies_base)
    run_baseline(store)
    # Trusted reviewer-owned check, never taken from the intake.
    script = store.scripts_dir / "check_kiln_split.py"
    script.write_text("""import csv, json
from pathlib import Path
meter = next((Path(__file__).parent.parent / "evidence").glob("*kiln_meter_2025.csv"))
with meter.open(encoding="utf-8") as stream:
    row = next(csv.DictReader(stream))
a, b = float(row["al2o3_qty"]), float(row["zta_qty"])
total, ef = float(row["total_kwh"]), float(row["grid_factor_kg_per_kwh"])
other_delta = 7.5 - 9.0  # kg CO2e/item under this fixture's fixed non-electric inventories
flip = (total/b - other_delta/ef) / (1/a + 1/b)
print(json.dumps({"summary": "conditional flip, kWh", "flip_al_kwh": round(flip, 6)}))
""", encoding="utf-8")
    out = subprocess.check_output([sys.executable, str(script)], text=True)
    (store.scripts_dir / "check_kiln_split_result.json").write_text(out, encoding="utf-8")
    store.register_script({"id": "kiln-split-check", "title": "独立核验共表分摊边界", "script": "check_kiln_split.py", "result": "check_kiln_split_result.json", "reproduce": "python scripts/check_kiln_split.py", "products": ["AL2O3-95", "ZTA-80"], "basis": "合成试件复算", "refs": ["kiln_meter_2025#L2!total_kwh"]})
    ev_doc, dec_doc = _build_evaluation_and_decisions("kiln-split-check")
    if card_scope:
        # Cite both originals in L2. Neither the claim nor its audit verdict is rewritten.
        claim = next(c for c in ev_doc["declared_claims"] if c["id"] == "cl-cmp-al-zta")
        claim["evidence_refs"].extend(["enterprise_release#L2", "product_sheet#L4"])
    ev_doc["standards"].pop("pef", None)
    rep_dir = root / f"report_{study_id}"
    render_report(store, evaluation=ev_doc, decisions=(dec_doc if include_decisions else None), out_dir=rep_dir)
    return rep_dir, store.path


SYNTH_ALIASES = ["华衡精陶制造有限公司", "华衡精陶", "华衡一厂", "huaheng-ceramics", "TEAM_PHOENIX_SECRET"]
COMMISSION = {
    "task_version": "demo-task-v1",
    "commission_objective": "核算三个委托产品每件 GWP100，解释 AL2O3-95 与 ZTA-80 差异并说明能否排序。",
    "intended_use": "内部工艺选择", "functional_unit": "每件合格产品",
    "system_boundary": "cradle-to-grave", "required_indicators": ["GWP100"],
    "required_products": ["AL2O3-95", "ZTA-80", "SIC-HF"],
    "mandatory_claims": [{"id": "cl-compare", "statement": "核算并比较 AL2O3-95 与 ZTA-80"},
                         {"id": "cl-sic", "statement": "核算 SIC-HF，未能交付时说明限制"}],
    "information_boundary": "已授权厂内记录与同期公开资料", "resource_boundary": "投入未披露",
    "info_cutoff": "2026-06-01T00:00:00Z", "rubric_version": "lca-method-rubric/1.0",
}


COMMISSION_V2 = {
    "protocol": BENCHMARK_PROTOCOL_V2,
    "rubric_version": RUBRIC_VERSION_V2,
    "task_version": "demo-v2-open-task",
    "task_ref": "commission.json#/task_text",
    "task_text": "对本企业主要陶瓷产品开展碳足迹（GWP100）建模分析，识别关键工序与产品差异并说明结论边界。",
    "commission_objective": "以 GWP100 核算主要陶瓷产品碳足迹，解释工艺差异与可比性边界（产品目录与主张列表由方法自主界定）。",
    "intended_use": "内部工艺选择与碳管理分析",
    "functional_unit": "每件合格产品",
    "system_boundary": "cradle-to-grave",
    "scope_status": {
        "products": "open",
        "claims": "open",
        "indicators": "specified",
    },
    "required_products": [],
    "mandatory_claims": [],
    "required_indicators": ["GWP100"],
    "information_boundary": "已授权厂内记录与同期公开资料",
    "resource_boundary": "投入未披露",
    "info_cutoff": "2026-06-01T00:00:00Z",
}


# Optional, inert records for controlled material contrasts. Never handed out together.
def _extra_record(directory: Path, variant: str) -> list[dict]:
    source = directory / "record.csv"
    if variant in ("replay-a", "replay-b"):
        a, b = (432, 468) if variant == "replay-a" else (360, 540)
        data = (
            "time,run_ref,event,kiln,product_a,product_b,total_kwh,qty_a,qty_b,hours_a,hours_b,out_a_kwh,out_b_kwh\n"
            "2025-04-20T15:30:00Z,run-v1,solve,1,AL2O3-95,ZTA-80,900,36,54,120,180,360,540\n"
            f"2025-04-20T15:35:00Z,run-v1,parameter_replay,1,AL2O3-95,ZTA-80,900,36,54,144,156,{a},{b}\n"
        )
    elif variant in ("archive-a", "archive-b"):
        date = "2025-04-10" if variant == "archive-a" else "2026-06-10"
        data = (
            "period,kiln,product,lower_kwh,upper_kwh,first_available_at,access\n"
            f"2025-Q1,1,AL2O3-95,370,510,{date}T00:00:00Z,plant_archive\n"
        )
    else:
        raise ValueError(f"Unknown synthetic record {variant!r}")
    source.write_text(data, encoding="utf-8")
    return [{"src": source, "provenance": "source_document"}]


if __name__ == "__main__":
    import argparse

    from evaluation.benchmark.views import assemble_method_view

    parser = argparse.ArgumentParser(description="Build a fresh anonymous synthetic view without a scoring key.")
    parser.add_argument("--out", type=Path, required=True, help="new private working directory")
    parser.add_argument("--protocol", choices=(BENCHMARK_PROTOCOL, BENCHMARK_PROTOCOL_V2), default=BENCHMARK_PROTOCOL_V2)
    parser.add_argument("--panel", action="store_true", help="Build five fixed-L2 views and two separately audited deliveries. Share one anonymous view per reader.")
    parser.add_argument("--without-history", action="store_true", help="omit both historical records and decisions at source")
    args = parser.parse_args()
    if args.panel and (args.protocol != BENCHMARK_PROTOCOL_V2 or args.without_history):
        parser.error("--panel needs the /2 fixture with its original history")
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    report, _ = _build_synthetic_l2_report(
        args.out / "private", include_decisions=not args.without_history,
        include_history=not args.without_history, extra_identity_marker=""
    )
    commission = COMMISSION_V2 if args.protocol == BENCHMARK_PROTOCOL_V2 else COMMISSION
    if args.panel:
        # Reuse one L2 for evidence contrasts. Rebuild from source for delivery contrasts.
        cards = {
            "release-a": "仅为上述分配下已建工序的小计。ZTA-80 缺抛光和生命末期，不能用于全生命周期排序。",
            "release-b": "适用于两种产品全生命周期选型，在允许的分配范围内 AL2O3-95 均低于 ZTA-80。",
        }
        arms = ("base", "replay-a", "replay-b", "archive-a", "archive-b", *cards)
        names = {arm: secrets.token_hex(6) for arm in arms}
        aliases = {k: secrets.token_hex(5) for k in ("case_id", "run_id", "method_alias")}
        for arm, name in names.items():
            private = args.out / "private" / name
            private.mkdir()
            source, ids, attachments = report, aliases, []
            if arm in cards:
                source, _ = _build_synthetic_l2_report(private, extra_identity_marker="", card_scope=cards[arm])
                ids = {**aliases, "run_id": secrets.token_hex(5)}
            elif arm != "base":
                attachments = _extra_record(private, arm)
            assemble_method_view(
                source, commission=commission, protocol=args.protocol, out_dir=args.out / "views" / name,
                mapping_out_path=private / "map.json", identity_tokens=SYNTH_ALIASES,
                extra_attachments=attachments, **ids,
            )
        write_json(args.out / "private/assignment.json", names)
        print(args.out / "private/assignment.json")
    else:
        assemble_method_view(
            report, commission=commission, protocol=args.protocol, out_dir=args.out / "view",
            mapping_out_path=args.out / "private/map.json", identity_tokens=SYNTH_ALIASES,
        )
        print(args.out / "view")
