"""Synthetic L2 releases, product studies and audit records shared across test suites."""

import json

from evaluation.baseline import run_baseline
from evaluation.frozen import sha
from evaluation.intake import intake_directory
from evaluation.locators import write_json
from evaluation.store import StudyStore


def _minimal_matrix_triplet(amount_co2=12.5, model_hash="mhash-1", cutoffs_list=None):
    """Valid minimal 2-process Tiangong native matrix triplet (root -> power)."""
    prepared = dict(
        modelHash=model_hash,
        model=dict(
            reference=dict(instanceId="inst-root", exchangeId="0"),
            instances=[
                dict(
                    id="inst-root",
                    process=dict(id="proc-root", version="01.00.000"),
                    exchanges=[
                        dict(id="0", direction="Output", unit="item", flow=dict(id="prod-A", version="01.00.000"), amount=1.0),
                        dict(id="1", direction="Input", unit="kWh", flow=dict(id="power", version="01.00.000"), amount=10.0),
                        dict(id="2", direction="Output", unit="kg", flow=dict(id="co2", version="01.00.000"), amount=amount_co2 - 5.0),
                    ],
                ),
                dict(
                    id="inst-pwr",
                    process=dict(id="proc-pwr", version="01.00.000"),
                    exchanges=[
                        dict(id="0", direction="Output", unit="kWh", flow=dict(id="power", version="01.00.000"), amount=1.0),
                        dict(id="1", direction="Output", unit="kg", flow=dict(id="co2", version="01.00.000"), amount=0.5),
                    ],
                ),
            ],
            connections=[
                dict(
                    supplier=dict(instanceId="inst-pwr", exchangeId="0"),
                    consumer=dict(instanceId="inst-root", exchangeId="1"),
                )
            ],
            cutoffs=cutoffs_list or [],
        ),
        numeric=dict(
            reference=dict(flow=dict(id="prod-A", version="01.00.000"), unit="item"),
            views=[
                dict(port=dict(instanceId="inst-root", exchangeId="0")),
                dict(port=dict(instanceId="inst-pwr", exchangeId="0")),
            ],
            a=[[0.0, 0.0], [10.0, 0.0]],
            b=[[amount_co2 - 5.0, 0.5]],
            c=[[1.0]],
            y=[1.0, 0.0],
            inventoryAxes=[dict(id="co2@01.00.000", unit="kg")],
            methodAxes=[dict(id="climate", version="EF3.1", unit="kg CO2e")],
        ),
    )
    prep_bytes = (json.dumps(prepared, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    result = dict(
        modelHash=model_hash,
        preparedArtifactSha256=sha(prep_bytes),
        completeLciaScores=True,
        x=[1.0, 10.0],
        g=[amount_co2],
        h=[amount_co2],
    )
    lcia = [dict(id="climate", version="EF3.1", unit="kg CO2e", amount=amount_co2)]
    return prep_bytes, result, lcia


def _tidas_process_doc(uuid="proc-root", version="01.00.000", name="烧成工序"):
    return dict(
        processDataSet=dict(
            processInformation=dict(
                dataSetInformation={
                    "common:UUID": uuid,
                    "name": {"baseName": [{"@xml:lang": "zh", "#text": name}]},
                },
                time={"common:referenceYear": 2025},
                geography={"locationOfOperationSupplyOrProduction": {"@location": "CN"}},
            ),
            administrativeInformation={
                "publicationAndOwnership": {"common:dataSetVersion": version}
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
                            "@refObjectId": "prod-A",
                            "@version": "01.00.000",
                            "common:shortDescription": [{"@xml:lang": "zh", "#text": "产品 A"}],
                        },
                    }
                ]
            ),
        )
    )


def _build_release_fixture(root, *, values_payload=None, tamper_meter=False, release_owner="owner-a"):
    proj_root = root / "projects"
    comp_dir = proj_root / "acme-ceramics"
    traj = comp_dir / "trajectory"
    files_dir = traj / "_files"
    snap_dir = traj / "t1"
    rel_dir = comp_dir / "releases" / "v1"
    idx_dir = proj_root / ".release-index" / "acme-ceramics"
    for d in (files_dir, snap_dir, rel_dir, idx_dir):
        d.mkdir(parents=True)

    prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5)
    res_b = (json.dumps(res_obj) + "\n").encode()
    lcia_b = (json.dumps(lcia_obj) + "\n").encode()
    proc_b = (json.dumps(_tidas_process_doc()) + "\n").encode()
    meter_b = b"item,kwh\nfurnace,900\n"
    v_obj = values_payload or {"climate": {"amount": 12.5, "unit": "kg CO2e", "version": "EF3.1"}}
    values_b = (json.dumps(v_obj) + "\n").encode()
    opinion_b = b"score: L1 final assessment\n"

    blob_map = {
        "runs/r1/work/case-a/output/prepared.json": prep_b,
        "runs/r1/work/case-a/output/result.json": res_b,
        "runs/r1/work/case-a/calc_lcia.json": lcia_b,
        "enterprise/sources/proc-root.json": proc_b,
        "enterprise/sources/meter.csv": meter_b,
        "runs/r1/work/values/case-a.json": values_b,
        "runs/r1/work/audit-report.md": opinion_b,
    }
    file_hashes = {}
    for rel_path, raw in blob_map.items():
        h = sha(raw)
        (files_dir / h).write_bytes(raw)
        file_hashes[rel_path] = h
    if tamper_meter:
        (files_dir / file_hashes["enterprise/sources/meter.csv"]).write_bytes(b"TAMPERED\n")

    ev_bytes = (json.dumps({"at": "2025-06-01T10:00:00Z", "event": "assistant", "session": "s1", "text": "采用机时分摊"}) + "\n").encode()
    (snap_dir / "events.jsonl").write_bytes(ev_bytes)
    manifest = dict(
        label="t1",
        count=1,
        events_sha256=sha(ev_bytes),
        session="s1",
        children=[],
        tasks=["r1"],
        files=file_hashes,
    )
    man_bytes = (json.dumps(manifest) + "\n").encode()
    (snap_dir / "manifest.json").write_bytes(man_bytes)
    man_sha = sha(man_bytes)

    delivery = dict(
        schema="lca-release/1",
        lock={"t1": man_sha},
        files={"t1": file_hashes},
        warnings=["demo-warning"],
        models=[dict(label="t1", directory="runs/r1/work/case-a", layout="native", products=["A"], missing=[])],
        plan=dict(
            release=dict(project="acme-ceramics", version="v1", owner=release_owner),
            scope="测试发布范围",
            timeline_limitation="仅保留主会话摘要",
            products=[dict(id="A", name="产品 A")],
            timeline=["t1"],
            expected_models=[
                dict(
                    label="t1",
                    directory="runs/r1/work/case-a",
                    case="mA",
                    product="A",
                    values="runs/r1/work/values/case-a.json",
                )
            ],
        ),
    )
    deliv_bytes = (json.dumps(delivery) + "\n").encode()
    (rel_dir / "delivery.json").write_bytes(deliv_bytes)
    deliv_sha = sha(deliv_bytes)
    write_json(
        idx_dir / "v1.json",
        dict(schema="lca-handoff/1", project="acme-ceramics", version="v1", sha256=deliv_sha, aliases=["美瓷科技"]),
    )
    return proj_root


def _make_two_product_study(
    root,
    study_id="ceramics-v1",
    *,
    co2_a=12.5,
    co2_b=14.0,
    demand_a=1.0,
    indicators=None,
    boundary="cradle-to-grave",
    branch="external",
    declared_claims=None,
):
    pkg = root / f"pkg-{study_id}"
    (pkg / "models" / "A" / "output").mkdir(parents=True)
    (pkg / "models" / "B" / "output").mkdir(parents=True)
    (pkg / "docs").mkdir(parents=True)
    (pkg / "history").mkdir(parents=True)

    for prod, co2, dem in (("A", co2_a, demand_a), ("B", co2_b, 1.0)):
        prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(co2, model_hash=f"mh-{prod}")
        if dem != 1.0:
            p_obj = json.loads(prep_b)
            p_obj["numeric"]["y"] = [dem, 0.0]
            prep_b = (json.dumps(p_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            from evaluation.frozen import sha

            res_obj["preparedArtifactSha256"] = sha(prep_b)
            res_obj["x"] = [dem, 10.0 * dem]
            res_obj["g"] = [co2 * dem]
            res_obj["h"] = [co2 * dem]
            lcia_obj[0]["amount"] = co2 * dem
        (pkg / "models" / prod / "output" / "prepared.json").write_bytes(prep_b)
        write_json(pkg / "models" / prod / "output" / "result.json", res_obj)
        write_json(pkg / "models" / prod / "calc_lcia.json", lcia_obj)

    (pkg / "docs" / "meter.csv").write_text("item,kwh\nshared_kiln,900\n", encoding="utf-8")
    (pkg / "docs" / "spec.md").write_text(
        "产品A和产品B共用电炉，无分表，按机时分配。\n产品B缺少抛光工序。\n声明：产品A碳足迹低于产品B。\n",
        encoding="utf-8",
    )
    (pkg / "history" / "events.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"at": "2025-05-01T08:00:00Z", "kind": "note", "session": "s1", "text": "初期暂按 50/50 均分电表"}, ensure_ascii=False),
                json.dumps({"at": "2025-05-02T09:00:00Z", "kind": "note", "session": "s1", "text": "拿到机时单，改为 120:180 分摊"}, ensure_ascii=False),
                json.dumps({"at": "2025-05-03T10:00:00Z", "kind": "tool", "session": "s1", "tool": "solve", "call": "c1", "text": "触发求解"}, ensure_ascii=False),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    default_claims = [
        dict(
            id="cl-repro",
            claim_text="产品 A 与 B 的已建模型可独立复算且符合清单边界要求",
            source_ref="spec#L1",
            products=["A", "B"],
            kind="claim",
            mapped_aspects=["II_completeness"],
            mapped_standards=["EPA"],
        ),
        dict(
            id="cl-cmp-ab",
            claim_text="在全部合理分摊条件下，产品 A 碳足迹始终低于产品 B",
            source_ref="spec#L3",
            products=["A", "B"],
            kind="compare",
            left="A",
            right="B",
            direction="left-right",
            mapped_aspects=["IV_modelling", "V_uncertainty"],
            mapped_standards=["GHG", "ECO"],
        ),
    ]
    manifest = dict(
        company="澄湾试件",
        version=study_id,
        branch=branch,
        boundary=boundary,
        products=[dict(id="A", name="陶瓷内衬 A"), dict(id="B", name="陶瓷内衬 B")],
        declared_claims=default_claims if declared_claims is None else declared_claims,
        models=[
            dict(case="mA", product="A", directory="models/A"),
            dict(case="mB", product="B", directory="models/B"),
        ],
    )
    if indicators is not None:
        manifest["indicators"] = indicators
    write_json(pkg / "manifest.json", manifest)
    base = root / "studies"
    intake_directory(pkg, study=study_id, base=base)
    store = StudyStore(study_id, base=base)
    run_baseline(store)
    return store


def _clean_epa_flow(target="kiln-meter", product="A"):
    return dict(
        id=f"epa-{target}",
        target=target,
        product=product,
        basis="实测电表",
        source="verified_measure",
        years=1,
        geography="same",
        technology=[True, True, True, True],
        market_share=0.9,
        adequate_period=True,
        refs=["meter#L2!kwh"],
    )


def _full_v7_evaluation_and_decisions():
    ev = dict(
        schema="lca-eval/7",
        facts=[
            dict(
                id="f-meter",
                object="kiln-A@1/1",
                products=["A", "B"],
                fact_type="allocated_by_runtime",
                evidence_level_claimed="E2",
                root_cause="foreground_evidence_gap",
                summary="两款共用同一只炉表，无分表，按 120:180 机时分摊",
                refs=["spec#L1", "meter#L2!kwh"],
            )
        ],
        aspects=dict(
            I_significance=dict(
                summary="已复算产品 A 与 B 的气候变化净值并开展 PEF 热点识别。",
                findings=[
                    dict(
                        id="sig-a-kiln",
                        stage="manufacturing",
                        products=["A"],
                        standard_refs=["PEF:6.3", "ISO:4.4"],
                        status="verified",
                        severity="S0",
                        root_cause="unspecified",
                        summary="产品 A 烧成阶段原生矩阵可独立复算且为主导热点",
                        refs=["native#/mA/panels/climate/net"],
                    )
                ],
            ),
            II_completeness=dict(
                summary="产品 B 缺失湿磨抛光及集尘泥处置工序，存在显著边界截断缺口。",
                findings=[
                    dict(
                        id="omit-polish-b",
                        stage="manufacturing",
                        products=["B"],
                        standard_refs=["PEF:4.6.4", "EPA:T12", "ISO:4.2.3.3"],
                        status="omitted",
                        severity="S3",
                        impact_share_est=0.14,
                        root_cause="foreground_evidence_gap",
                        summary="产品 B 缺失湿磨抛光及集尘泥处置工序",
                        remediation_action="补测产品 B 湿磨抛光电耗、水耗及集尘泥处置清单并重算",
                        limitation="当前结果仅代表已建烧成小计",
                        refs=["spec#L2"],
                    ),
                    dict(
                        id="ok-kiln-a",
                        stage="manufacturing",
                        products=["A"],
                        standard_refs=["EPA:T12"],
                        status="verified",
                        severity="S0",
                        root_cause="unspecified",
                        summary="产品 A 烧成阶段边界与主原料流已核实",
                        refs=["native#/mA/panels/climate/net"],
                    ),
                ],
            ),
            III_data_quality=dict(
                summary="A 炉电为共表机时分摊，与 EPA 原卡实测声明冲突；背景库电力因子缺少省级实时更新。",
                findings=[
                    dict(
                        id="bg-grid-gap",
                        stage="manufacturing",
                        products=["A", "B"],
                        standard_refs=["PEF:4.6.5", "CN:附件8"],
                        status="incomplete",
                        severity="S2",
                        impact_share_est=0.08,
                        root_cause="background_db_gap",
                        summary="背景电网排放因子仍使用较旧全国均值，缺少区域电网精细化背景数据集",
                        remediation_action="替换最新省级电网排放因子并记录背景库版本号",
                        refs=["meter#L2!kwh"],
                    )
                ],
            ),
            IV_modelling=dict(
                summary="共表电炉按机时分摊，存在多情景边界敏感性。",
                findings=[
                    dict(
                        id="alloc-shared-kiln",
                        stage="manufacturing",
                        products=["A", "B"],
                        standard_refs=["ISO:4.3.4"],
                        status="conditional",
                        severity="S1",
                        root_cause="foreground_modeling_error",
                        summary="共表电炉机时分摊未经独立电表校核",
                        remediation_action="加装支路电表以物理拆分替代机时分摊",
                        refs=["spec#L1"],
                    )
                ],
            ),
            V_uncertainty=dict(
                summary="联合约束可行域跨零且 ecoinvent 谱系方差尚未传播至全模型。",
                findings=[],
            ),
            VI_enterprise_consistency=dict(
                summary="企业总电表 900 kWh 已纳入联合约束，待补分线核对。",
                findings=[
                    dict(
                        id="ent-meter-check",
                        stage="enterprise_wide",
                        products=["A", "B"],
                        standard_refs=["GHG:Ch9"],
                        status="verified",
                        severity="S0",
                        root_cause="unspecified",
                        summary="两款产品电量分配之和与工厂总电表 900 kWh 闭合",
                        refs=["meter#L2!kwh"],
                    )
                ],
            ),
        ),
        calculations=[
            dict(
                id="meter-bounds",
                tool="bounds",
                aspect="V_uncertainty",
                products=["A", "B"],
                unit="kWh",
                basis="共表总电量 900 kWh，A-B 差值联合可行域",
                refs=["meter#L2!kwh"],
                input=dict(
                    variables=["A", "B"],
                    target={"A": 1, "B": -1},
                    constraints=[
                        dict(id="sum", layer="H", a={"A": 1, "B": 1}, lo=900, hi=900, source="meter#L2!kwh"),
                        dict(id="a_rng", layer="E", a={"A": 1}, lo=350, hi=550, group="g1", source="spec#L1"),
                        dict(id="b_rng", layer="E", a={"B": 1}, lo=350, hi=550, group="g2", source="spec#L1"),
                    ],
                ),
            )
        ],
        standards=dict(
            pef=dict(
                datasets=[
                    dict(
                        id="ds-kiln-A",
                        product="A",
                        path="company",
                        operated=True,
                        access=True,
                        company_specific=True,
                        all_ef_categories=True,
                        complete_partition=True,
                        total_impact=100,
                        no_direct_basis="无直接排放",
                        basis="企业运营烧成数据集",
                        refs=["meter#L2!kwh"],
                        rows=[
                            dict(
                                id="r-pwr",
                                kind="activity",
                                impact=100,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="external",
                                fact_ids=["f-meter"],
                                basis="厂内台账核查",
                            )
                        ],
                    ),
                    dict(
                        id="ds-kiln-B",
                        product="B",
                        path="company",
                        operated=True,
                        access=True,
                        company_specific=True,
                        all_ef_categories=True,
                        complete_partition=True,
                        total_impact=100,
                        no_direct_basis="无直接排放",
                        basis="企业运营烧成数据集 B",
                        refs=["spec#L2"],
                        rows=[
                            dict(
                                id="r-pwr-b",
                                kind="activity",
                                impact=100,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="厂内台账核查",
                            )
                        ],
                    ),
                ],
                study=[
                    dict(
                        id="B",
                        product="B",
                        modeled_scope="仅已建烧成小计，未含抛光与集尘泥处置",
                        basis="已建范围",
                        single_score=True,
                        relevant=["ds-kiln-B"],
                        rows=[dict(id="ds-kiln-B", weight=100, basis="烧成")],
                        refs=["spec#L2"],
                    )
                ],
            ),
            epa=dict(
                flows=[
                    dict(
                        id="epa-kiln-A",
                        target="kiln-A@1/1",
                        product="A",
                        basis="原卡声明现场实测",
                        source="verified_measure",
                        years=1,
                        geography="same",
                        technology=[True, True, True, True],
                        market_share=0.85,
                        adequate_period=True,
                        refs=["meter#L2!kwh"],
                    )
                ],
                processes=[
                    dict(
                        id="epa-proc-B",
                        target="proc-B@1",
                        product="B",
                        scope="烧成预期流型",
                        basis="独立工艺清单",
                        refs=["spec#L2"],
                        rows=[
                            dict(id="reference", expected=1, evaluated=1, weight=10, basis="主产品"),
                            dict(id="energy", expected=1, evaluated=1, weight=10, basis="电力"),
                            dict(id="solid", expected=1, evaluated=0, weight=5, basis="缺失抛光泥"),
                        ],
                    )
                ],
            ),
            ilcd=dict(
                datasets=[
                    dict(
                        id="ilcd-A",
                        target="ds-A",
                        product="A",
                        ratings=dict(TeR=1, GR=2, TiR=1, C=2, P=2, M=2),
                        basis={k: "数据集评级依据" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                        refs=["spec#L1"],
                    )
                ]
            ),
            ecoinvent=dict(
                exchanges=[
                    dict(
                        id="eco-A-pwr",
                        target="ex-pwr",
                        product="A",
                        database_version="ecoinvent 3.9.1",
                        unit="kWh",
                        central_value=360.0,
                        base_variance=0.0006,
                        ratings=dict(reliability=2, completeness=2, temporal=1, geographic=2, technology=1),
                        basis={k: "谱系依据" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                        propagated=False,
                        refs=["meter#L2!kwh"],
                    )
                ]
            ),
            normative=[
                dict(
                    code="ISO",
                    depth="scope_only",
                    clauses=[
                        dict(clause="4.3.4", topic="多功能性分配层级", state="supported", basis="目录与物理依据核查", refs=["spec#L1"])
                    ],
                ),
                dict(
                    code="CN",
                    depth="public_guide",
                    clauses=[
                        dict(clause="附件8", topic="代表性与可追溯性", state="conditional", basis="电力分摊待补支路表计", refs=["meter#L2!kwh"])
                    ],
                ),
            ],
        ),
        declared_claims=[
            dict(
                id="cl-repro",
                claim_text="产品 A 与 B 的已建模型可独立复算且符合清单边界要求",
                products=["A", "B"],
                mapped_aspects=["II_completeness"],
                mapped_standards=["EPA"],
                status="conditional",
                summary="A 与 B 已建模型矩阵均可独立复算，但 B 缺失抛光工序且存在 EPA 实测前提冲突。",
                conditions="仅限已建烧成范围复算，不代表摇篮到坟墓完整或实测分表成立。",
                upgrade_condition="补齐 B 抛光工序与 A/B 支路电表计量后复评。",
                evidence_refs=["native#/mA/panels/climate/net", "native#/mB/panels/climate/net", "spec#L2"],
            ),
            dict(
                id="cl-cmp-ab",
                claim_text="在全部合理分摊条件下，产品 A 碳足迹始终低于产品 B",
                products=["A", "B"],
                kind="compare",
                left="A",
                right="B",
                direction="left-right",
                mapped_aspects=["IV_modelling", "V_uncertainty"],
                mapped_standards=["GHG", "ECO"],
                status="refuted",
                summary="在全部合理观测约束下，无法得出 A 始终优于 B，原全称优胜命题被可行反例推翻。",
                counterexample="A=550 kWh、B=350 kWh 满足总表 900 kWh 与单线边界，此时 A 用电反超 B。",
                upgrade_condition="安装并核验 A/B 独立支路电表，并补齐 B 抛光工序。",
                evidence_refs=["calc#/meter-bounds/result/layers/HE", "meter#L2!kwh"],
            ),
        ],
    )
    dec = dict(
        scope=dict(summary="完整梳理共表电量分摊决策脉络"),
        chains=[
            dict(
                id="dc-meter",
                topic="共表电炉分摊从均分改为机时比例",
                products=["A", "B"],
                context="初期缺少支路电表暂按 50/50 均分，随后获取机时记录 120:180。",
                alternatives=[dict(option="50/50 均分", disposition="rejected", reason="未反映两款实际烧成时长差异")],
                decision="改用 120:180 机时分摊共用炉表总量 900 kWh。",
                implementation=dict(status="model_updated", target="mA / mB", before_value=450, after_value=360, unit="kWh", notes="已进入复算模型"),
                refs=["h1.e1", "h1.e2", "meter#L2!kwh", "native#/mA/detail/graph/columns/0/instance"],
            )
        ],
    )
    return ev, dec
