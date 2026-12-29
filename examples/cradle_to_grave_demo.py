"""End-to-end cradle-to-grave multi-product LCA evaluation & decision-chain demo.

Exercises BOTH subject-neutral intake modes via the real `bin/lca-eval` CLI:
  1. Universal Local Directory Mode (`intake --dir`): synthetic enterprise
     "华衡精陶制造有限公司" with 3 products (complete modeled + omitted stages +
     undelivered), 6 canonical LCA evaluation aspects (I–VI), 5 international/national
     standards, Hard Invariants 1/2/3, embedded calculators, an independent registered
     verification script, human modeling logs, decision chains, 3-book HTML/SVG/Markdown/
     6-CSV/remediation_backlog.json reports, and independent readback verification.
  2. Production Frozen Release Mode (`intake --company`): synthetic `lca-handoff/1` +
     `lca-release/1` revised version (`v2`), plus `diff` and read-only `archive`.

Strictly isolated: writes only to a temporary directory (or `--out` if specified)
and NEVER touches `.local/studies/` or any neighboring repository.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "lca-eval"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.frozen import sha  # noqa: E402
from evaluation.locators import write_json  # noqa: E402
from evaluation.sdk import open_study  # noqa: E402


def _cli(args, *, cwd=None):
    proc = subprocess.run(
        [str(BIN), *args],
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"CLI failed ({proc.returncode}): {' '.join(args)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else proc.stdout


def _matrix_triplet(amount_co2, *, prod_flow, model_hash):
    powder_co2 = round(amount_co2 - 7.0, 6)
    direct_co2 = 2.0
    prepared = dict(
        modelHash=model_hash,
        model=dict(
            reference=dict(instanceId="inst-root", exchangeId="0"),
            instances=[
                dict(
                    id="inst-root",
                    process=dict(id="11111111-1111-1111-1111-111111111111", version="01.00.000"),
                    exchanges=[
                        dict(id="0", direction="Output", unit="item", flow=dict(id=prod_flow, version="01.00.000"), amount=1.0),
                        dict(id="1", direction="Input", unit="kWh", flow=dict(id="flow-grid-power", version="01.00.000"), amount=10.0),
                        dict(id="2", direction="Input", unit="kg", flow=dict(id="flow-ceramic-powder", version="01.00.000"), amount=10.0),
                        dict(id="3", direction="Output", unit="kg", flow=dict(id="flow-co2", version="01.00.000"), amount=direct_co2),
                    ],
                ),
                dict(
                    id="inst-power",
                    process=dict(id="22222222-2222-2222-2222-222222222222", version="01.00.000"),
                    exchanges=[
                        dict(id="0", direction="Output", unit="kWh", flow=dict(id="flow-grid-power", version="01.00.000"), amount=1.0),
                        dict(id="1", direction="Output", unit="kg", flow=dict(id="flow-co2", version="01.00.000"), amount=0.5),
                    ],
                ),
                dict(
                    id="inst-powder",
                    process=dict(id="33333333-3333-3333-3333-333333333333", version="01.00.000"),
                    exchanges=[
                        dict(id="0", direction="Output", unit="kg", flow=dict(id="flow-ceramic-powder", version="01.00.000"), amount=1.0),
                        dict(id="1", direction="Output", unit="kg", flow=dict(id="flow-co2", version="01.00.000"), amount=round(powder_co2 / 10.0, 6)),
                    ],
                ),
            ],
            connections=[
                dict(
                    supplier=dict(instanceId="inst-power", exchangeId="0"),
                    consumer=dict(instanceId="inst-root", exchangeId="1"),
                ),
                dict(
                    supplier=dict(instanceId="inst-powder", exchangeId="0"),
                    consumer=dict(instanceId="inst-root", exchangeId="2"),
                ),
            ],
            cutoffs=[],
        ),
        numeric=dict(
            reference=dict(flow=dict(id=prod_flow, version="01.00.000"), unit="item"),
            views=[
                dict(port=dict(instanceId="inst-root", exchangeId="0")),
                dict(port=dict(instanceId="inst-power", exchangeId="0")),
                dict(port=dict(instanceId="inst-powder", exchangeId="0")),
            ],
            inventoryAxes=[dict(id="flow-co2@01.00.000", unit="kg")],
            methodAxes=[dict(id="climate", version="EF3.1", unit="kg CO2e")],
            a=[[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [10.0, 0.0, 0.0]],
            b=[[direct_co2, 0.5, round(powder_co2 / 10.0, 6)]],
            c=[[1.0]],
            y=[1.0, 0.0, 0.0],
        ),
    )
    prep_bytes = (json.dumps(prepared, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    result = dict(
        preparedArtifactSha256=sha(prep_bytes),
        modelHash=model_hash,
        completeLciaScores=True,
        x=[1.0, 10.0, 10.0],
        g=[amount_co2],
        h=[amount_co2],
    )
    lcia = [dict(id="climate", version="EF3.1", unit="kg CO2e", amount=amount_co2)]
    return prep_bytes, result, lcia


def _build_local_directory_package(root):
    pkg = root / "huaheng-ceramics-v1-pkg"
    for sub in ("models/AL2O3-95/output", "models/ZTA-80/output", "docs", "history"):
        (pkg / sub).mkdir(parents=True)

    # 2 delivered native models (3rd product SIC-HF intentionally undelivered!)
    for prod, co2, flow_id in (("AL2O3-95", 12.5, "flow-al2o3-95"), ("ZTA-80", 14.0, "flow-zta-80")):
        prep_b, res_obj, lcia_obj = _matrix_triplet(co2, prod_flow=flow_id, model_hash=f"hh-{prod}-v1")
        (pkg / "models" / prod / "output" / "prepared.json").write_bytes(prep_b)
        write_json(pkg / "models" / prod / "output" / "result.json", res_obj)
        write_json(pkg / "models" / prod / "calc_lcia.json", lcia_obj)

    # Realistic source evidence documents (physically self-consistent with native matrix!)
    (pkg / "docs" / "kiln_meter_2025.csv").write_text(
        "batch,equipment,total_kwh,al2o3_runtime_h,zta_runtime_h,al2o3_qty,zta_qty,grid_factor_kg_per_kwh\n"
        "2025-Q1,shared_electric_kiln_1,900,120,180,36,54,0.50\n",
        encoding="utf-8",
    )
    (pkg / "docs" / "process_spec.md").write_text(
        "# 华衡精陶制造有限公司工艺与边界记录 (2025)\n"
        "1. AL2O3-95 与 ZTA-80 共用 1 号高温电炉，厂内仅装总电表（900 kWh/批），无支路分表，目前按 120:180 机时分摊（AL2O3-95 批产 36 件、ZTA-80 批产 54 件，机时分摊后均为 10 kWh/件）；设备额定功率约束下单线批耗电允许区间为 350–550 kWh/批。\n"
        "2. ZTA-80 湿磨抛光工序及抛光集尘泥外运处置未录入当前模型，生命末期 (EOL) 阶段亦缺失。\n"
        "3. SIC-HF 碳化硅高频阀座因试产期数据不全，本版未交付计算模型。\n"
        "4. AL2O3-95 单件烧成入料 10.0 kg，出料与挥发合计 9.8–10.1 kg，废瓷回用率 R2=0.50；总碳足迹 12.5 kg CO2e/件含上游陶瓷粉体 5.5 + 烧成用电 5.0（电网因子 0.50 kg CO2e/kWh）+ 粘结剂烧失直接排放 2.0 kg CO2e/件。\n",
        encoding="utf-8",
    )
    # Valid TIDAS process dataset for kiln
    write_json(
        pkg / "docs" / "tidas_kiln_process.json",
        dict(
            processDataSet=dict(
                processInformation=dict(
                    dataSetInformation={
                        "common:UUID": "11111111-1111-1111-1111-111111111111",
                        "name": {"baseName": [{"@xml:lang": "zh", "#text": "高温陶瓷电炉烧成"}]},
                    },
                    time={"common:referenceYear": 2025},
                    geography={"locationOfOperationSupplyOrProduction": {"@location": "CN-JS"}},
                ),
                administrativeInformation={
                    "publicationAndOwnership": {"common:dataSetVersion": "01.00.000"}
                },
                exchanges=dict(
                    exchange=[
                        {
                            "@dataSetInternalID": "0",
                            "exchangeDirection": "Output",
                            "meanAmount": 1.0,
                            "resultingAmount": 1.0,
                            "unit": "item",
                            "referenceToFlowDataSet": {
                                "@refObjectId": "flow-al2o3-95",
                                "@version": "01.00.000",
                                "common:shortDescription": [{"@xml:lang": "zh", "#text": "95% 氧化铝耐磨陶瓷内衬"}],
                            },
                        },
                        {
                            "@dataSetInternalID": "1",
                            "exchangeDirection": "Input",
                            "meanAmount": 10.0,
                            "resultingAmount": 10.0,
                            "unit": "kWh",
                            "referenceToFlowDataSet": {
                                "@refObjectId": "flow-grid-power",
                                "@version": "01.00.000",
                                "common:shortDescription": [{"@xml:lang": "zh", "#text": "华东区域电网电力"}],
                            },
                        },
                    ]
                ),
            )
        ),
    )
    # Opinion / self-assessment draft -> MUST be automatically isolated into deferred!
    (pkg / "docs" / "self_assessment_draft.md").write_text(
        "# 生产自评草稿\n本模型经内部核查已达到 L1 可用级别并完全符合 ISO 14044 合规要求。\n",
        encoding="utf-8",
    )

    # Human modeling logs & event log inside history/
    (pkg / "history" / "modeling_log_v1.md").write_text(
        "# 建模修订纪要 v0.1 (2025-04-12)\n"
        "- 1 号高温电炉缺少支路分表，首版暂按 50/50 均分（各 450 kWh/批）。\n"
        "- 电网因子暂用 2023 年华东电网平均值 0.50 kg CO2e/kWh。\n",
        encoding="utf-8",
    )
    (pkg / "history" / "modeling_log_v2.md").write_text(
        "# 建模修订纪要 v0.2 (2025-04-20)\n"
        "- 拿到设备部机时台账（AL2O3-95 120h / ZTA-80 180h），改为 120:180 机时分摊（360 / 540 kWh）并重算矩阵。\n"
        "- ZTA-80 抛光工序暂未补建，仅在汇报 PPT 说明中备注限制。\n"
        "- 讨论过用绿电凭证替换背景电网因子，暂未获取正式绿证序列号，未改动模型。\n",
        encoding="utf-8",
    )
    (pkg / "history" / "events.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"at": "2025-04-12T09:00:00Z", "kind": "note", "session": "human-team", "text": "首版按 50/50 均分共表炉电"}, ensure_ascii=False),
                json.dumps({"at": "2025-04-20T14:00:00Z", "kind": "note", "session": "human-team", "text": "按机时 120:180 更新分摊并重跑矩阵求解"}, ensure_ascii=False),
                json.dumps({"at": "2025-04-20T15:30:00Z", "kind": "tool", "session": "human-team", "tool": "solve", "call": "run-v1", "status": "ok", "output": "mAL2O3=12.5, mZTA=14.0", "text": "完成两款产品矩阵重算"}, ensure_ascii=False),
                json.dumps({"at": "2025-04-21T10:00:00Z", "kind": "note", "session": "human-team", "text": "仅在文稿中标注 ZTA-80 缺少抛光工序，未更新求解矩阵"}, ensure_ascii=False),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    write_json(
        pkg / "manifest.json",
        dict(
            company="华衡精陶制造有限公司",
            version="v1",
            title="华衡精陶制造有限公司 · 多产品从摇篮到坟墓 LCA 数据质量评测 (v1)",
            branch="external",
            boundary="cradle-to-grave",
            indicators=["EF3.1-25"],
            background_db=dict(name="ecoinvent", version="3.9.1"),
            period="2025-Q1",
            products=[
                dict(id="AL2O3-95", name="95% 氧化铝耐磨陶瓷内衬"),
                dict(id="ZTA-80", name="氧化锆增韧陶瓷内衬"),
                dict(id="SIC-HF", name="碳化硅高频阀座"),
            ],
            declared_claims=[
                dict(
                    id="cl-repro",
                    claim_text="AL2O3-95 与 ZTA-80 已建原生模型在当前边界内可独立复算且符合清单要求",
                    source_ref="process_spec#L1",
                    products=["AL2O3-95", "ZTA-80"],
                    kind="claim",
                    mapped_aspects=["II_completeness"],
                    mapped_standards=["EPA", "GBCFP"],
                ),
                dict(
                    id="cl-cmp-al-zta",
                    claim_text="在全部物理合理分摊条件下，AL2O3-95 碳足迹始终低于 ZTA-80",
                    source_ref="process_spec#L2",
                    products=["AL2O3-95", "ZTA-80"],
                    kind="compare",
                    left="AL2O3-95",
                    right="ZTA-80",
                    direction="left-right",
                    mapped_aspects=["IV_modelling", "V_uncertainty"],
                    mapped_standards=["ISO", "ECO"],
                ),
                dict(
                    id="cl-sic",
                    claim_text="SIC-HF 碳化硅高频阀座具备可核验的单产品生命周期碳足迹核算结果",
                    source_ref="process_spec#L4",
                    products=["SIC-HF"],
                    kind="claim",
                    mapped_aspects=["II_completeness"],
                    mapped_standards=["GBCFP"],
                ),
            ],
            models=[
                dict(case="mAL2O3", product="AL2O3-95", directory="models/AL2O3-95", stage="cradle-to-grave"),
                dict(case="mZTA", product="ZTA-80", directory="models/ZTA-80", stage="cradle-to-gate-partial"),
            ],
        ),
    )
    return pkg


def _build_evaluation_and_decisions(script_id):
    carbon_scope = "单件 GWP100，已建工序合计，允许的共表分配"
    evaluation = dict(
        schema="lca-eval/7",
        facts=[
            dict(
                id="f-kiln-meter",
                object="kiln-al2o3@1/1",
                products=["AL2O3-95", "ZTA-80"],
                fact_type="allocated_by_runtime",
                evidence_level_claimed="E2",
                root_cause="foreground_evidence_gap",
                summary="AL2O3-95 与 ZTA-80 共用 1 号电炉总表 900 kWh，无支路分表，按 120:180 机时分摊",
                value=900,
                value_ref="kiln_meter_2025#L2!total_kwh",
                refs=["process_spec#L2", "kiln_meter_2025#L2!total_kwh"],
            ),
            dict(
                id="f-grid-proxy",
                object="grid-power-cn-js",
                products=["AL2O3-95", "ZTA-80"],
                fact_type="secondary_database",
                evidence_level_claimed="E3",
                root_cause="background_db_gap",
                summary="电力排放因子采用华东区域电网二级数据库均值 0.50 kg CO2e/kWh",
                value=0.50,
                value_ref="kiln_meter_2025#L2!grid_factor_kg_per_kwh",
                refs=["kiln_meter_2025#L2!grid_factor_kg_per_kwh", "process_spec#L5"],
            ),
        ],
        aspects=dict(
            I_significance=dict(
                summary="按现有机时分摊，AL2O3-95 每件排放 12.5 kg CO2e，粉体生产和烧成用电合计占 84%。可优先调查这两项，还不能据此估计减排量。",
                findings=[
                    dict(
                        id="sig-al2o3-kiln",
                        stage="manufacturing",
                        products=["AL2O3-95"],
                        standard_refs=["ISO40:4.2", "ISO:4.4"],
                        status="verified",
                        severity="S0",
                        root_cause="unspecified",
                        summary="工艺记录列出的粉体和烧成用电合计占 AL2O3-95 已建工序排放的 84%（5.5 加 5.0，再除以 12.5）。",
                        limitation="这里按机时分给 AL2O3-95 的 360 kWh 是估计值。复算总量不能独立验证分项。",
                        refs=["process_spec#L5", "kiln_meter_2025#L2!total_kwh", "native#/mAL2O3/panels/climate/net"],
                    ),
                ],
            ),
            II_completeness=dict(
                summary="AL2O3-95 的投入产出范围与质量守恒相容。ZTA-80 漏了湿磨抛光、废物处置和生命末期，不能据此比较完整生命周期。SIC-HF 没有交付模型。",
                findings=[
                    dict(
                        id="ok-al2o3-c2g",
                        stage="manufacturing",
                        products=["AL2O3-95"],
                        standard_refs=["PEF:4.6.4", "GBCFP:6.3"],
                        status="verified",
                        severity="S0",
                        root_cause="unspecified",
                        summary="AL2O3-95 原生矩阵独立复算残差 < 1e-12，单件质量守恒残差区间跨零",
                        refs=["native#/mAL2O3/panels/climate/net", "calc#/mass-bal-al2o3/result/zero_possible"],
                    ),
                    dict(
                        id="omit-zta-polish-eol",
                        stage="end_of_life",
                        products=["ZTA-80"],
                        standard_refs=["EPA:T12", "GBCFP:6.3"],
                        status="omitted",
                        severity="S3",
                        impact_share_est=0.14,
                        root_cause="foreground_evidence_gap",
                        summary="ZTA-80 缺失湿磨抛光工序、集尘泥处置及生命末期 (EOL) 阶段",
                        remediation_action="补测 ZTA-80 湿磨抛光能耗、集尘泥处置及 EOL 清单并重算",
                        limitation="当前结果仅为已建烧成小计，不可代表完整摇篮到坟墓足迹",
                        refs=["process_spec#L3"],
                    ),
                    dict(
                        id="undeliv-sic",
                        stage="cross_stage",
                        products=["SIC-HF"],
                        standard_refs=["GBCFP:6.3"],
                        status="missing",
                        severity="S3",
                        root_cause="foreground_evidence_gap",
                        summary="SIC-HF 未交付计算模型，保留在企业预期产品分母中",
                        remediation_action="完成 SIC-HF 试产期清单采数并交付原生计算三件套",
                        refs=["process_spec#L4"],
                    ),
                ],
            ),
            III_data_quality=dict(
                summary="两款产品共用一只电表，各自用电量只能估算。电网排放因子沿用 2023 年区域平均值。",
                findings=[
                    dict(
                        id="warn-shared-meter",
                        stage="manufacturing",
                        products=["AL2O3-95", "ZTA-80"],
                        standard_refs=["PEF:4.6.5", "EPA:T5", "CN:附件8"],
                        status="conditional",
                        severity="S2",
                        impact_share_est=0.18,
                        root_cause="foreground_evidence_gap",
                        summary="1 号高温电炉无支路分表，按机时分摊引发 PEF/EPA/ecoinvent 实测前提冲突",
                        remediation_action="先查同批次的负荷、运行时段和设备记录，仍不能区分时再安排分表计量",
                        limitation="无法排除单炉批次功率波动导致的反超区间",
                        refs=["process_spec#L2", "kiln_meter_2025#L2!total_kwh", f"script:{script_id}#/summary"],
                    ),
                    dict(
                        id="bg-grid-factor-gap",
                        stage="manufacturing",
                        products=["AL2O3-95", "ZTA-80"],
                        standard_refs=["CN:附件8"],
                        status="incomplete",
                        severity="S2",
                        impact_share_est=0.08,
                        root_cause="background_db_gap",
                        summary="华东区域电网因子使用二级数据库 2023 年均值，缺乏当年省级电网最新更新",
                        remediation_action="更新至 2025 年最新省级区域电网因子并记录背景库版本",
                        refs=["kiln_meter_2025#L2!grid_factor_kg_per_kwh"],
                    ),
                ],
            ),
            IV_modelling=dict(
                summary="按 120 与 180 小时分电，两款产品恰好都是每件 10 kWh。需要用同批设备记录核对两条线的实际负荷。",
                findings=[
                    dict(
                        id="alloc-kiln-runtime",
                        stage="manufacturing",
                        products=["AL2O3-95", "ZTA-80"],
                        standard_refs=["ISO:4.3.4", "PEF:4.4.8"],
                        status="conditional",
                        severity="S1",
                        root_cause="foreground_modeling_error",
                        summary="共用 1 号高温电炉尚未物理拆分，现行 120:180 机时分摊对跨产品比较敏感",
                        remediation_action="用同批负荷记录核对按机时分摊的假设，再同步重算两款产品",
                        refs=["process_spec#L2"],
                    ),
                ],
            ),
            V_uncertainty=dict(
                summary="只改变用电分摊，AL2O3-95 每批分到 424.8 kWh 时两款产品每件排放相同。允许范围为 350–550 kWh，已建工序的排名也会变。",
                findings=[],
            ),
            VI_enterprise_consistency=dict(
                summary="按给定数据，入厂 945 kWh 扣去损耗 45 kWh，和炉表 900 kWh 相符。总量相符仍不能确定每款产品用了多少电。",
                findings=[
                    dict(
                        id="ent-power-reconcile",
                        stage="enterprise_wide",
                        products=["AL2O3-95", "ZTA-80"],
                        standard_refs=["CN:附件8"],
                        status="verified",
                        severity="S0",
                        root_cause="unspecified",
                        summary="2025-Q1 厂区 900 kWh 消耗与 945 kWh 电网入厂含 45 kWh 线损总账闭合",
                        refs=["calc#/power-check/result/factor", "kiln_meter_2025#L2!total_kwh"],
                    ),
                ],
            ),
        ),
        calculations=[
            dict(
                id="meter-bounds",
                comparison_scope="两条线的批用电量差，限于共表分配",
                tool="bounds",
                aspect="V_uncertainty",
                unit="kWh/批",
                products=["AL2O3-95", "ZTA-80"],
                basis="共表总电量 900 kWh/批（绑定原表），结合额定功率允许区间 350–550 kWh/批求批电量联合可行域",
                refs=["kiln_meter_2025#L2!total_kwh", "process_spec#L2"],
                source_bindings=[
                    dict(ref="kiln_meter_2025#L2!total_kwh", path="/constraints/0/lo"),
                    dict(ref="kiln_meter_2025#L2!total_kwh", path="/constraints/0/hi"),
                ],
                input=dict(
                    variables=["AL", "ZTA"],
                    target={"AL": 1, "ZTA": -1},
                    constraints=[
                        dict(id="sum", layer="H", a={"AL": 1, "ZTA": 1}, lo=900, hi=900, source="kiln_meter_2025#L2!total_kwh"),
                        dict(id="al_rng", layer="E", a={"AL": 1}, lo=350, hi=550, group="line_bounds", source="process_spec#L2"),
                        dict(id="zta_rng", layer="E", a={"ZTA": 1}, lo=350, hi=550, group="line_bounds", source="process_spec#L2"),
                    ],
                ),
            ),
            dict(
                id="mass-bal-al2o3",
                tool="balance",
                aspect="II_completeness",
                products=["AL2O3-95"],
                basis="AL2O3-95 烧成单件质量平衡复核（入料 10.0 kg vs 出料与挥发 9.8–10.1 kg）",
                refs=["process_spec#L5"],
                input=dict(
                    basis="单件质量平衡",
                    rows=[
                        dict(id="in", role="input", quantity="mass", unit="kg", boundary="kiln", interval=[10.0, 10.0], basis="坯体入炉"),
                        dict(id="out", role="output", quantity="mass", unit="kg", boundary="kiln", interval=[9.8, 10.1], basis="成品与挥发"),
                    ],
                ),
            ),
            dict(
                id="power-check",
                tool="power",
                aspect="VI_enterprise_consistency",
                products=["AL2O3-95", "ZTA-80"],
                basis="2025-Q1 厂区电力进出与加权排放因子核对",
                refs=["kiln_meter_2025#L2!total_kwh"],
                input=dict(
                    site="华衡一厂",
                    month="2025-Q1",
                    unit="kWh",
                    factor_unit="kg CO2e/kWh",
                    consumed=900,
                    export=0,
                    loss=45,
                    storage_change=0,
                    supply=[dict(id="grid_js", inflow=945, used=900, factor=0.50)],
                ),
            ),
            dict(
                id="alloc-scenarios",
                comparison_scope=carbon_scope,
                tool="scenarios",
                aspect="V_uncertainty",
                products=["AL2O3-95", "ZTA-80"],
                basis="基于 kiln_meter_2025.csv（900 kWh，36 vs 54 件，0.50 kg CO2e/kWh）与非电工艺差额 -1.50 kg CO2e/件精确推导各分摊情景单件差额（AL2O3-95 − ZTA-80）",
                refs=["kiln_meter_2025#L2!total_kwh", "process_spec#L2", f"script:{script_id}#/summary"],
                input=dict(
                    unit="kg CO2e/件",
                    delta=0.2,
                    rows=[
                        dict(id="runtime_120_180", basis="按 120:180 机时分摊（360 vs 540 kWh，均 10 kWh/件）", difference=[-1.5, -1.5]),
                        dict(id="equal_50_50", basis="按 50/50 均分（各 450 kWh，12.5 vs 8.333 kWh/件）", difference=[0.583333, 0.583333]),
                        dict(id="power_bounds_extreme", basis="单线额定功率允许边界 350–550 kWh 极值区间", difference=[-1.731481, 2.898148]),
                    ],
                ),
            ),
            dict(
                id="alloc-flip-point",
                comparison_scope=carbon_scope,
                unit="kg CO2e/件",
                tool="flip",
                aspect="V_uncertainty",
                products=["AL2O3-95", "ZTA-80"],
                basis="单件差额线性响应 Δ(E_AL) = -1.5 + 0.50*E_AL/36 - 0.50*(900-E_AL)/54 = -59/6 + (5/216)*E_AL，求解 [350, 550] kWh 内排序翻转点",
                refs=["kiln_meter_2025#L2!total_kwh", "process_spec#L2", f"script:{script_id}#/flip_al_kwh"],
                input=dict(
                    intercept=-59.0 / 6.0,
                    slope=5.0 / 216.0,
                    delta=0.0,
                    range=[350.0, 550.0],
                ),
            ),
        ],
        standards=dict(
            pef=dict(
                dnm=dict(processes=[dict(id="kiln-al2o3", operated=True, access=True, relevant=True, tier="1", basis="企业自营高温烧成工序")]),
                datasets=[
                    dict(
                        id="ds-kiln-al2o3",
                        product="AL2O3-95",
                        process="11111111-1111-1111-1111-111111111111@01.00.000",
                        path="company",
                        operated=True,
                        access=True,
                        company_specific=True,
                        all_ef_categories=True,
                        complete_partition=True,
                        total_impact=12.5,
                        basis="企业运营高温电炉数据集（粉体 5.5 + 外购电 5.0 + 工艺直接排放 2.0 = 12.5 kg CO2e）",
                        refs=["kiln_meter_2025#L2!total_kwh", "native#/mAL2O3/panels/climate/net"],
                        rows=[
                            dict(
                                id="kiln-al2o3@powder",
                                kind="activity",
                                impact=5.5,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="上游 95% 氧化铝粉体采购台账内部复核",
                            ),
                            dict(
                                id="kiln-al2o3@1/1",
                                kind="activity",
                                impact=5.0,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="external",
                                basis="原卡声明外部核验实测（程序将与共表机时分摊事实自动对账）",
                            ),
                            dict(
                                id="kiln-al2o3@direct",
                                kind="direct",
                                impact=2.0,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="粘结剂烧失直接排放内部复核",
                            ),
                        ],
                    ),
                    dict(
                        id="ds-kiln-zta",
                        product="ZTA-80",
                        path="company",
                        operated=True,
                        access=True,
                        company_specific=True,
                        all_ef_categories=True,
                        complete_partition=True,
                        total_impact=14.0,
                        basis="ZTA-80 已建烧成段数据集（粉体 7.0 + 外购电 5.0 + 直接排放 2.0 = 14.0 kg CO2e）",
                        refs=["process_spec#L3", "native#/mZTA/panels/climate/net"],
                        rows=[
                            dict(
                                id="kiln-zta@powder",
                                kind="activity",
                                impact=7.0,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="氧化锆增韧粉体采购台账内部复核",
                            ),
                            dict(
                                id="kiln-zta@1/1",
                                kind="activity",
                                impact=5.0,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="按机时分摊用电",
                            ),
                            dict(
                                id="kiln-zta@direct",
                                kind="direct",
                                impact=2.0,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="已建烧成直接排放",
                            ),
                        ],
                    ),
                ],
                study=[
                    dict(
                        id="AL2O3-95",
                        product="AL2O3-95",
                        modeled_scope="单气候轴复算，且 1 号电炉存在共表机时分摊前提冲突",
                        basis="AL2O3-95 研究级 DQR（自动按 §4.6.5.8 从 ds-kiln-al2o3 派生）",
                        single_score=True,
                        relevant=["ds-kiln-al2o3"],
                        rows=[dict(id="ds-kiln-al2o3", weight=12.5, basis="烧成总贡献 12.5 kg CO2e")],
                        refs=["kiln_meter_2025#L2!total_kwh"],
                    ),
                    dict(
                        id="ZTA-80",
                        product="ZTA-80",
                        modeled_scope="单气候轴已建烧成小计，未含湿磨抛光、集尘泥处置与 EOL",
                        basis="ZTA-80 研究级 DQR（自动按 §4.6.5.8 从 ds-kiln-zta 派生）",
                        single_score=True,
                        relevant=["ds-kiln-zta"],
                        rows=[dict(id="ds-kiln-zta", weight=14.0, basis="已建烧成贡献 14.0 kg CO2e")],
                        refs=["process_spec#L3"],
                    ),
                ],
                hotspots=[],
                cutoffs=[
                    dict(
                        id="co-al2o3",
                        product="AL2O3-95",
                        scope="final_exclusions",
                        denominator_basis="单件完整质量 10 kg",
                        exclusion_basis="仅排除微量模具脱模剂",
                        closure_basis="按单件质量台账核对",
                        categories=["climate"],
                        process_and_flows=dict(mass=dict(total=10.0, excluded=[0.0, 0.12], numerator_unit="kg", denominator_unit="kg", basis="配方质量", resolved=True)),
                        process=dict(mass=dict(total=10.0, excluded=[0.0, 0.10], numerator_unit="kg", denominator_unit="kg", basis="烧成工序质量", resolved=True)),
                        refs=["process_spec#L5"],
                    )
                ],
                cff=[
                    dict(
                        id="cff-al2o3",
                        product="AL2O3-95",
                        unit="kg CO2e",
                        basis="废瓷破碎回用 CFF 核算 (R2=0.50)",
                        quality_basis="PEF Annex C 默认参数",
                        A=0.5,
                        B=0.0,
                        R1=0.15,
                        R2=0.50,
                        R3=0.0,
                        heat=0.0,
                        electricity=0.0,
                        Qin_over_Qp=1.0,
                        Qout_over_Qp=0.85,
                        Ev=8.0,
                        Erecycled=3.5,
                        ErecyclingEoL=2.2,
                        Ev_star=8.0,
                        Eer=0.0,
                        Eheat=0.0,
                        Eelectricity=0.0,
                        LHV=0.0,
                        Ed=0.9,
                        refs=["process_spec#L5"],
                    )
                ],
            ),
            epa=dict(
                flows=[
                    dict(
                        id="epa-kiln-al2o3",
                        target="kiln-al2o3@1/1",
                        product="AL2O3-95",
                        basis="原卡填报为现场实测（程序将与共表机时分摊事实自动对账）",
                        source="verified_measure",
                        years=1,
                        geography="same",
                        technology=[True, True, True, True],
                        market_share=0.90,
                        adequate_period=True,
                        refs=["kiln_meter_2025#L2!total_kwh"],
                    )
                ],
                processes=[
                    dict(
                        id="epa-proc-zta",
                        target="proc-zta@1",
                        product="ZTA-80",
                        scope="烧成与后加工预期流型",
                        basis="独立工艺流型清单",
                        refs=["process_spec#L3"],
                        rows=[
                            dict(id="reference", expected=1, evaluated=1, weight=10, basis="主产品"),
                            dict(id="energy", expected=1, evaluated=1, weight=10, basis="电力"),
                            dict(id="solid_waste", expected=1, evaluated=0, weight=5, basis="缺失抛光集尘泥"),
                        ],
                    )
                ],
                reviews=[
                    dict(
                        id="epa-rev-al2o3",
                        product="AL2O3-95",
                        target="11111111-1111-1111-1111-111111111111@01.00.000",
                        scope="烧成单元过程内部技术评审",
                        basis="仅见内部质量组评审记录，尚无独立第三方同行评审",
                        reviews=[dict(type="internal_review", third_party=False, evidence="企业内部评审单")],
                        refs=["process_spec#L1"],
                    )
                ],
            ),
            ilcd=dict(
                datasets=[
                    dict(
                        id="ilcd-al2o3",
                        target="kiln-al2o3@1/1",
                        product="AL2O3-95",
                        ratings=dict(TeR=1, GR=2, TiR=1, C=2, P=2, M=2),
                        basis={k: "数据集质量评级依据" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                        refs=["tidas_kiln_process#/processDataSet/processInformation/time/common:referenceYear"],
                    )
                ]
            ),
            ecoinvent=dict(
                exchanges=[
                    dict(
                        id="eco-kiln-power",
                        target="kiln-al2o3@1/1",
                        product="AL2O3-95",
                        database_version="ecoinvent 3.9.1",
                        exchange_type="intermediate",
                        unit="kWh",
                        central_value=360.0,
                        base_variance=0.0006,
                        ratings=dict(reliability=1, completeness=2, temporal=1, geographic=2, technology=1),
                        basis={k: "谱系评级依据" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                        propagated=False,
                        refs=["kiln_meter_2025#L2!total_kwh"],
                    )
                ]
            ),
            normative=[
                dict(
                    code="ISO",
                    depth="scope_only",
                    clauses=[dict(clause="4.3.4", topic="多功能性与共用设施分配层级", state="scope_checked", basis="仅据公开范围与物理依据核查共用电表拆分", refs=["process_spec#L2"])],
                ),
                dict(
                    code="GBCFP",
                    depth="scope_only",
                    clauses=[dict(clause="6.3", topic="系统边界与生命末期完整性", state="conditional", basis="ZTA-80 缺失抛光与 EOL 阶段", refs=["process_spec#L3"])],
                ),
                dict(
                    code="CN",
                    depth="public_guide",
                    clauses=[dict(clause="附件8", topic="实测代表性与因子溯源", state="conditional", basis="1 号电炉待加装支路分表以替代机时分摊", refs=["kiln_meter_2025#L2!total_kwh"])],
                ),
                dict(
                    code="TIDAS",
                    depth="scope_only",
                    clauses=[dict(clause="processDataSet", topic="过程 UUID@版本与交换结构范围核查", state="scope_checked", basis="烧成过程 JSON 通过结构解析与引用一致核验", refs=["tidas_kiln_process#/processDataSet/processInformation/dataSetInformation/common:UUID"])],
                ),
                dict(
                    code="EPD",
                    applicable=False,
                    applicability_basis="本次评测为企业内部质量把关，未对外签发 III 型环境声明",
                    depth="scope_only",
                    clauses=[],
                ),
            ],
        ),
        declared_claims=[
            dict(
                id="cl-repro",
                claim_text="AL2O3-95 与 ZTA-80 已建原生模型在当前边界内可独立复算且符合清单要求",
                products=["AL2O3-95", "ZTA-80"],
                kind="claim",
                mapped_aspects=["II_completeness"],
                mapped_standards=["EPA", "GBCFP"],
                status="conditional",
                summary="两款已交付模型原生矩阵均可独立精确复算（残差 <1e-12），但存在共表前提冲突及 ZTA-80 缺抛光与 EOL 限制。",
                conditions="仅限对当前已建烧成矩阵边界内的数值重现成立，不得外推为完整摇篮到坟墓无缺陷数据集。",
                upgrade_condition="加装 1 号电炉支路分表并补齐 ZTA-80 抛光与 EOL 过程后复评。",
                evidence_refs=["native#/mAL2O3/panels/climate/net", "native#/mZTA/panels/climate/net", "calc#/mass-bal-al2o3/result/zero_possible"],
            ),
            dict(
                id="cl-cmp-al-zta",
                claim_text="在全部物理合理分摊条件下，AL2O3-95 碳足迹始终低于 ZTA-80",
                products=["AL2O3-95", "ZTA-80"],
                kind="compare",
                left="AL2O3-95",
                right="ZTA-80",
                direction="left-right",
                comparison_scope=carbon_scope, unit="kg CO2e/件", relation="lower",
                mapped_aspects=["IV_modelling", "V_uncertainty"],
                mapped_standards=["ISO", "ECO"],
                status="refuted",
                summary="在已建工序内就能找到 AL2O3-95 每件排放更高的可行分摊。ZTA-80 仍缺抛光等工序，完整生命周期的排序未知。",
                counterexample="在满足总表 900 kWh 与单线边界 350–550 kWh 的可行点 AL2O3-95=550 kWh（36 件合 15.28 kWh/件，单件电碳 7.64 + 工艺 7.5 = 15.14 kg CO2e）vs ZTA-80=350 kWh（54 件合 6.48 kWh/件，单件电碳 3.24 + 工艺 9.0 = 12.24 kg CO2e）下，AL2O3-95 单件碳足迹反超 ZTA-80（+2.90 kg CO2e）。",
                upgrade_condition="先核查同期设备记录能否将用电范围限定在翻转点一侧。全生命周期比较还须补齐缺失工序。",
                evidence_refs=["calc#/meter-bounds/result/layers/HE", "calc#/alloc-scenarios/result/state", "calc#/alloc-flip-point/result/roots", "kiln_meter_2025#L2!total_kwh"],
            ),
            dict(
                id="cl-sic",
                claim_text="SIC-HF 碳化硅高频阀座具备可核验的单产品生命周期碳足迹核算结果",
                products=["SIC-HF"],
                kind="claim",
                mapped_aspects=["II_completeness"],
                mapped_standards=["GBCFP"],
                status="undelivered",
                summary="SIC-HF 未交付计算模型，无法形成可复算的生命周期核算结果。",
                upgrade_condition="完成试产清单采数并交付完整原生计算三件套后启动评测。",
                evidence_refs=["process_spec#L4"],
            ),
        ],
    )

    decisions = dict(
        scope=dict(
            summary="梳理华衡精陶 2025-Q1 建模修订纪要与操作事件，区隔真实进入求解矩阵与仅改文稿/仅讨论项。",
            limitation="建模历史来自人类团队修订纪要与摘要日志，未记录逐条中间试算脚本源码。",
        ),
        chains=[
            dict(
                id="dc-kiln-alloc",
                aspect_id="IV_modelling",
                topic="1 号高温电炉共用总表分摊从 50/50 均分切换为 120:180 机时比例",
                products=["AL2O3-95", "ZTA-80"],
                context="首版建模时厂区未装支路分表，暂用 50/50 均分（各 450 kWh）；4 月 20 日获取设备部机时台账 120h:180h。",
                alternatives=[dict(option="继续按 50/50 均分", disposition="rejected", reason="未反映两款内衬实际烧成时长差异")],
                decision="改用 120:180 机时比例拆分 900 kWh 总电量（AL2O3-95 360 kWh / ZTA-80 540 kWh）并重跑矩阵求解。",
                implementation=dict(
                    status="model_updated",
                    target="mAL2O3 / mZTA",
                    before_value=450,
                    after_value=360,
                    unit="kWh",
                    notes="已进入最终矩阵求解并复算闭合（仍须加装支路分表消除分摊不确定性）",
                ),
                refs=["h1.e1", "h1.e2", "h1.e3", "modeling_log_v1#L2", "modeling_log_v2#L2", "native#/mAL2O3/detail/graph/ports/1/amount"],
            ),
            dict(
                id="dc-polishing-note",
                aspect_id="II_completeness",
                topic="ZTA-80 湿磨抛光及集尘泥处置缺失仅在文稿说明而未补建模型",
                products=["ZTA-80"],
                context="建模团队知悉 ZTA-80 需经湿磨抛光并产生集尘泥，但当期未采齐抛光机能耗与危废台账。",
                alternatives=[dict(option="用行业近似值暂估补建抛光工序", disposition="deferred", reason="决定留待下季度实测补齐")],
                decision="本版不补建抛光与 EOL 过程，仅在汇报文稿备注边界限制。",
                implementation=dict(
                    status="document_only",
                    target="汇报说明文稿（未进入 mZTA 求解矩阵）",
                    notes="模型求解结果仍为已建烧成小计，未体现抛光与 EOL 排放",
                ),
                refs=["h1.e4", "modeling_log_v2#L3", "process_spec#L3"],
            ),
            dict(
                id="dc-grid-gec",
                aspect_id="VI_enterprise_consistency",
                topic="讨论采用绿电凭证替换华东区域电网因子（未落地）",
                products=["AL2O3-95", "ZTA-80"],
                context="团队讨论在二期引入绿电采购凭证降低用电排放因子，但尚未拿到可核验的绿证序列号。",
                alternatives=[dict(option="按口头绿电比例下调电网因子", disposition="rejected", reason="缺乏可核验绿证权益凭证，存在重复宣称风险")],
                decision="维持华东电网二级因子 0.50 kg CO2e/kWh 不变，待取得正式绿证后再评估。",
                implementation=dict(status="discussed_only", target="电力背景因子", notes="模型保持 0.50 kg CO2e/kWh 未改"),
                refs=["modeling_log_v2#L4", "tidas_kiln_process#/processDataSet/exchanges/exchange/1/meanAmount"],
            ),
        ],
    )
    return evaluation, decisions


def _build_frozen_production_release_v2(root):
    """Build a valid lca-handoff/1 + lca-release/1 frozen production package (v2: sub-metered AL2O3-95=11.2)."""
    projects = root / "prod-projects"
    proj = projects / "huaheng-ceramics"
    files_dir = proj / "trajectory" / "_files"
    snap_dir = proj / "trajectory" / "t2"
    rel_dir = proj / "releases" / "v2"
    idx_dir = projects / ".release-index" / "huaheng-ceramics"
    for d in (files_dir, snap_dir, rel_dir, idx_dir):
        d.mkdir(parents=True)

    blobs = {}

    def put_blob(rel_path, raw_bytes):
        h = sha(raw_bytes)
        (files_dir / h).write_bytes(raw_bytes)
        blobs[rel_path] = h
        return h

    for prod, co2, flow_id in (("AL2O3-95", 11.2, "flow-al2o3-95"), ("ZTA-80", 14.0, "flow-zta-80")):
        prep_b, res_obj, lcia_obj = _matrix_triplet(co2, prod_flow=flow_id, model_hash=f"hh-{prod}-v2")
        put_blob(f"runs/r2/work/{prod}/output/prepared.json", prep_b)
        put_blob(f"runs/r2/work/{prod}/output/result.json", (json.dumps(res_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        put_blob(f"runs/r2/work/{prod}/calc_lcia.json", (json.dumps(lcia_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    put_blob("enterprise/sources/submeter_v2.csv", "equipment,al2o3_kwh,zta_kwh\nkiln_submeter,320,580\n".encode("utf-8"))

    events_raw = (
        json.dumps({"at": "2025-05-10T09:00:00Z", "event": "assistant", "session": "s2", "text": "v2 安装支路电表，AL2O3-95 实测 320 kWh"}, ensure_ascii=False)
        + "\n"
    ).encode("utf-8")
    (snap_dir / "events.jsonl").write_bytes(events_raw)

    snap_manifest = dict(
        label="t2",
        count=1,
        events_sha256=sha(events_raw),
        session="s2",
        children=[],
        tasks=["r2"],
        coverage="full",
        files=blobs,
    )
    snap_bytes = (json.dumps(snap_manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (snap_dir / "manifest.json").write_bytes(snap_bytes)
    snap_sha = sha(snap_bytes)

    delivery = dict(
        schema="lca-release/1",
        lock={"t2": snap_sha},
        files={"t2": blobs},
        warnings=[],
        models=[
            dict(label="t2", directory="runs/r2/work/AL2O3-95", layout="native", products=["AL2O3-95"], missing=[]),
            dict(label="t2", directory="runs/r2/work/ZTA-80", layout="native", products=["ZTA-80"], missing=[]),
        ],
        plan=dict(
            release=dict(project="huaheng-ceramics", version="v2", owner="production-team"),
            products=[
                dict(id="AL2O3-95", name="95% 氧化铝耐磨陶瓷内衬"),
                dict(id="ZTA-80", name="氧化锆增韧陶瓷内衬"),
                dict(id="SIC-HF", name="碳化硅高频阀座"),
            ],
            expected_models=[
                dict(case="mAL2O3", product="AL2O3-95", label="t2", directory="runs/r2/work/AL2O3-95"),
                dict(case="mZTA", product="ZTA-80", label="t2", directory="runs/r2/work/ZTA-80"),
            ],
            timeline=["t2"],
        ),
    )
    deliv_bytes = (json.dumps(delivery, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    deliv_sha = sha(deliv_bytes)
    (rel_dir / "delivery.json").write_bytes(deliv_bytes)

    write_json(
        idx_dir / "v2.json",
        dict(schema="lca-handoff/1", project="huaheng-ceramics", version="v2", sha256=deliv_sha, aliases=["华衡精陶"]),
    )
    return projects


def run_demo(out_root=None):
    ctx = None
    if out_root is None:
        ctx = tempfile.TemporaryDirectory(prefix="lca-c2g-demo-")
        work = Path(ctx.name)
    else:
        work = Path(out_root).resolve()
        work.mkdir(parents=True, exist_ok=True)

    try:
        studies_base = work / "studies"
        # === Track 1: Universal Local Directory Mode (Human Team Package) ===
        pkg_dir = _build_local_directory_package(work)
        intake_v1 = _cli(["--base", str(studies_base), "intake", "--dir", str(pkg_dir), "--study", "huaheng-v1"])
        baseline_v1 = _cli(["--base", str(studies_base), "baseline", "huaheng-v1"])

        # Verify CLI `read` across evidence, native recomputation, and history handle diff!
        read_check = _cli(
            [
                "--base",
                str(studies_base),
                "read",
                "huaheng-v1",
                "kiln_meter_2025#L2!total_kwh",
                "native#/mAL2O3/panels/climate/net",
                "baseline#/summary/undelivered_products",
            ]
        )
        diff_logs = _cli(["--base", str(studies_base), "read", "huaheng-v1", "--diff", "modeling_log_v1", "modeling_log_v2"])

        # Register an independent reviewer Python verification script & its real JSON output inside study scripts/
        wb = open_study("huaheng-v1", base=studies_base)
        verifier_script = wb.store.scripts_dir / "check_kiln_split.py"
        verifier_script.write_text(
            "import csv, json, pathlib\n"
            "ev_dir = pathlib.Path(__file__).resolve().parent.parent / 'evidence'\n"
            "meter_file = next(ev_dir.glob('*kiln_meter_2025.csv'))\n"
            "row = next(csv.DictReader(meter_file.open(encoding='utf-8')))\n"
            "total = float(row['total_kwh'])\n"
            "h_al, h_zta = float(row['al2o3_runtime_h']), float(row['zta_runtime_h'])\n"
            "q_al, q_zta = float(row['al2o3_qty']), float(row['zta_qty'])\n"
            "ef = float(row['grid_factor_kg_per_kwh'])\n"
            "non_elec_diff = 7.5 - 9.0  # AL2O3-95 (5.5+2.0) - ZTA-80 (7.0+2.0)\n"
            "def delta(e_al):\n"
            "    e_zta = total - e_al\n"
            "    return round(non_elec_diff + ef * (e_al / q_al - e_zta / q_zta), 6)\n"
            "al_kwh = total * h_al / (h_al + h_zta)\n"
            "zta_kwh = total * h_zta / (h_al + h_zta)\n"
            "flip_al = round((-non_elec_diff + ef * total / q_zta) / (ef * (1.0 / q_al + 1.0 / q_zta)), 6)\n"
            "out = {\n"
            "    'al_kwh': al_kwh, 'zta_kwh': zta_kwh,\n"
            "    'delta_runtime': delta(al_kwh), 'delta_50_50': delta(total / 2.0),\n"
            "    'delta_lo': delta(350.0), 'delta_hi': delta(550.0), 'flip_al_kwh': flip_al,\n"
            "    'summary': f'120:180 差额={delta(al_kwh):+.3f}, 50/50 差额={delta(total/2.0):+.3f}, [350,550] 区间=[{delta(350.0):+.3f}, {delta(550.0):+.3f}] kg CO2e/件, 翻转点 E_AL={flip_al:.1f} kWh'\n"
            "}\n"
            "print(json.dumps(out, ensure_ascii=False))\n",
            encoding="utf-8",
        )
        run_res = subprocess.run([sys.executable, str(verifier_script)], capture_output=True, text=True, check=True)
        (wb.store.scripts_dir / "check_kiln_split_result.json").write_text(run_res.stdout, encoding="utf-8")
        wb.register_script(
            dict(
                id="kiln-split-check",
                title="独立核验共表机时分摊、单件碳足迹差额边界与排序翻转点",
                script="check_kiln_split.py",
                result="check_kiln_split_result.json",
                reproduce="python scripts/check_kiln_split.py",
                products=["AL2O3-95", "ZTA-80"],
                basis="直接读取冻结原件 kiln_meter_2025.csv 复核 120:180、50/50 与 [350, 550] kWh 边界下的单件碳足迹差额与翻转点",
                refs=["kiln_meter_2025#L2!total_kwh", "process_spec#L2"],
            )
        )

        ev_doc, dec_doc = _build_evaluation_and_decisions("kiln-split-check")
        ev_file = work / "evaluation_v1.json"
        dec_file = work / "decisions_v1.json"
        write_json(ev_file, ev_doc)
        write_json(dec_file, dec_doc)

        check_v1 = _cli(
            [
                "--base",
                str(studies_base),
                "check",
                "huaheng-v1",
                "--eval",
                str(ev_file),
                "--decisions",
                str(dec_file),
                "--save",
            ]
        )
        report_dir = work / "report-huaheng-v1"
        report_v1 = _cli(["--base", str(studies_base), "report", "huaheng-v1", "--out", str(report_dir)])
        verify_v1 = _cli(["--base", str(studies_base), "verify", str(report_dir)])

        # === Track 2: Production Frozen Release Mode (v2) + Version Diff + Archive ===
        projects_dir = _build_frozen_production_release_v2(work)
        intake_v2 = _cli(
            [
                "--base",
                str(studies_base),
                "intake",
                "--company",
                "huaheng-ceramics",
                "--version",
                "v2",
                "--projects",
                str(projects_dir),
                "--study",
                "huaheng-v2",
            ]
        )
        baseline_v2 = _cli(["--base", str(studies_base), "baseline", "huaheng-v2"])
        version_diff = _cli(["--base", str(studies_base), "diff", "huaheng-v1", "huaheng-v2"])
        archive_v2 = _cli(["--base", str(studies_base), "archive", "huaheng-v2"])

        summary = dict(
            track1_directory_mode=dict(
                study=intake_v1["id"],
                deferred_isolated=intake_v1["deferred"],
                verified_models=baseline_v1["summary"]["verified_models"],
                undelivered_products=baseline_v1["summary"]["undelivered_products"],
                read_net_al2o3=read_check["native#/mAL2O3/panels/climate/net"],
                history_diff_lines=diff_logs["total"],
                eval_schema=check_v1["evaluation"]["schema"],
                eval_status=check_v1["evaluation"]["status"],
                premise_conflicts=check_v1["evaluation"]["standards"]["summary"]["total_premise_conflicts"],
                remediation_backlog=check_v1["evaluation"]["summary"]["remediation_backlog"],
                claim_statuses=check_v1["evaluation"]["summary"]["claim_statuses"],
                decision_chains=check_v1["decisions"]["summary"]["chains"],
                report_schema=report_v1["schema"],
                report_edition=report_v1["edition"],
                report_verified=verify_v1["ok"],
                verified_tables=verify_v1["checked_tables"],
                files_checked=verify_v1["files_checked"],
                report_dir=str(report_dir) if out_root is not None else "<temp>",
            ),
            track2_release_mode=dict(
                study=intake_v2["id"],
                verified_models=baseline_v2["summary"]["verified_models"],
                diff_schema=version_diff["schema"],
                models_changed=version_diff["models_changed"],
                al2o3_delta=next(d["delta"] for d in version_diff["model_deltas"] if d["product"] == "AL2O3-95"),
                archive_schema=archive_v2.get("schema") or archive_v2.get("kind"),
            ),
        )
        assert check_v1["evaluation"]["schema"] == "lca-check/7"
        assert check_v1["evaluation"]["status"] == "ready"
        assert report_v1["schema"] == "lca-report/7"
        assert verify_v1["schema"] == "lca-verify/7"
        assert verify_v1["ok"] is True
        for req_book in (
            "index.html",
            "aspects.html",
            "decisions.html",
            "report.md",
            "aspects.md",
            "decisions.md",
            "remediation_backlog.json",
        ):
            assert (report_dir / req_book).is_file(), f"missing v7 report output: {req_book}"
        for core_csv in (
            "aspects-standards.csv",
            "recomputation.csv",
            "gaps-backlog.csv",
            "facts-premises.csv",
            "declared-claims.csv",
            "decisions-effort.csv",
        ):
            assert core_csv in verify_v1["checked_tables"], f"missing core CSV: {core_csv}"
        assert summary["track1_directory_mode"]["deferred_isolated"] == 1
        assert summary["track1_directory_mode"]["premise_conflicts"] >= 2
        assert summary["track1_directory_mode"]["remediation_backlog"] >= 1
        assert version_diff["schema"] == "lca-diff/7"
        assert archive_v2["schema"] == "lca-eval-study/7"
        assert abs(summary["track2_release_mode"]["al2o3_delta"] - (-1.3)) < 1e-9
        return summary
    finally:
        if ctx is not None:
            ctx.cleanup()


def main():
    parser = argparse.ArgumentParser(description="Run v7 cradle-to-grave multi-product end-to-end demo.")
    parser.add_argument("--out", type=Path, default=None, help="Optional directory to keep rendered demo reports")
    args = parser.parse_args()
    print(json.dumps(run_demo(args.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
