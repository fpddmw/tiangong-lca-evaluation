"""Pure LCA mathematical and international/national standard calculators.

Every calculator is deterministic and side-effect-free. No 137-item state machine
or automatic compliance signing lives here.
"""

from ..constraints import solve
from . import data_quality as dq
from . import modelling as md
from . import propagation as pr
from . import reconciliation as rc
from . import significance as sg
from . import synthesis as sy
from .completeness_methods import epa as epa_coverage
from .completeness_methods import graph, omission
from .exchange_quality import reviewed as epa_review
from .measure import (
    allocation,
    compare,
    completeness,
    contribution,
    cutoff,
    cutoff_details,
    dqr,
    evidence,
    ledger,
    quality,
    reconcile,
)
from .uncertainty import flip, morris, scenarios, sensitivity, simulate

CALCULATORS = {
    # Core LCA mathematical & physical checks
    "solve": (md.solve, "技术矩阵重解 (Mx=f, g=Bx, h=Cg)", "matrix"),
    "contribution": (contribution, "直接贡献、正负抵消与项目热点", "significance"),
    "difference": (sg.difference, "跨方案/跨产品差额主因分解", "significance"),
    "completeness": (completeness, "全生命周期预期工序覆盖率", "completeness"),
    "graph-check": (graph, "技术系统过程连接核验", "completeness"),
    "omission-impact": (omission, "遗漏工序/流影响占比界限", "completeness"),
    "balance": (ledger, "质量/元素/能量/水量物理守恒平衡", "completeness"),
    "cutoff": (cutoff, "PEF 3% 双分母截断简要核查（兼容子入口，优先用 cutoff-details）", "pef"),
    "cutoff-details": (cutoff_details, "PEF 3% 双分母截断核查（含分项明细与单位校验）", "pef"),
    "bounds": (solve, "联合物理约束可辨识区间 (LP)", "identifiability"),
    "allocation": (allocation, "共用设施/共表分摊敏感性", "modelling"),
    "multifunctionality": (md.multifunction, "ISO/PEF 多功能性层级核查", "modelling"),
    "substitution": (md.substitution, "系统扩展替代信用核算", "modelling"),
    "cff": (md.cff, "PEF 循环足迹公式 (CFF)", "pef"),
    "reconcile": (reconcile, "企业厂期总账与多产品对账", "enterprise"),
    "shared-process": (sy.shared, "多产品共享过程版本与边界一致性", "enterprise"),
    "benchmark": (sy.benchmark, "七项可比性门控的外部 EPD/文献对标", "enterprise"),
    "compare": (compare, "模型值与外部原表/声明数值对照（兼容子入口，外部对标优先用 benchmark）", "enterprise"),
    "evidence": (evidence, "同源证据聚类与冲突区间", "quality"),
    "quality": (quality, "贡献加权五维质量分布", "quality"),
    "dqr": (dqr, "四维加权 DQR 通用聚合（兼容子入口，PEF 评定优先用 pef-dqr）", "pef"),
    # Authoritative international standard calculators
    "pef-hotspots": (sg.hotspots, "EU PEF 附件 I §6.3 四层热点", "pef"),
    "pef-dnm": (dq.dnm, "EU PEF 数据需求矩阵 (DNM)", "pef"),
    "pef-dqr": (dq.pef, "EU PEF 数据质量评级 (表 20–25)", "pef"),
    "epa-dqi": (dq.epa, "US EPA 流级五维 DQI", "epa"),
    "epa-completeness": (epa_coverage, "US EPA 过程流类型完整性", "epa"),
    "epa-review": (epa_review, "US EPA 表 10 过程评审 DQI", "epa"),
    "ilcd-dqr": (dq.ilcd, "JRC ILCD 数据集六维 DQR", "ilcd"),
    "pedigree": (dq.pedigree, "ecoinvent v3 谱系附加方差子步骤（兼容子入口，完整参数优先用 pedigree-uncertainty）", "ecoinvent"),
    "pedigree-uncertainty": (pr.lognormal, "ecoinvent v3 交换流对数正态完整参数（基础+谱系）", "ecoinvent"),
    # Uncertainty & robustness
    "monte-carlo": (pr.propagate, "技术矩阵级配对蒙特卡洛传播 (Mx=f 重解)", "uncertainty"),
    "simulate": (simulate, "显式参数公式配对不确定性传播 (非矩阵)", "uncertainty"),
    "scenarios": (scenarios, "多情景方向与 δ 稳健性", "uncertainty"),
    "flip": (flip, "结论翻转点求解", "uncertainty"),
    "morris": (morris, "Morris 全局敏感性筛选", "uncertainty"),
    "sensitivity": (sensitivity, "局部与一阶/总效敏感性分析", "uncertainty"),
    # Domain reconciliations (CN MEE carbon guide / PEF / TIDAS)
    "power": (rc.power, "厂月电力平衡、损耗与加权因子", "reconciliation"),
    "rights": (rc.rights, "跨厂绿电/权益凭证防重复分配", "reconciliation"),
    "gases": (rc.gases, "温室气体分项与化石/生物源/土地利用对账", "reconciliation"),
}


# Redundant/sub-step compatibility entries kept callable in CALCULATORS for backward
# compatibility, while hidden from primary recommended menus.
COMPAT_CALCULATORS = {
    "cutoff": "cutoff-details",
    "dqr": "pef-dqr",
    "pedigree": "pedigree-uncertainty",
    "compare": "benchmark",
}


def calculator(name):
    """Return (fn, description, category) for a pure LCA calculator by canonical name."""
    if name not in CALCULATORS:
        raise KeyError(f"unknown calculator: {name}")
    return CALCULATORS[name]


def list_calculators(*, primary_only=False):
    """Return sorted metadata rows for pure LCA calculators (optionally primary menu only)."""
    rows = []
    for k, (_, desc, cat) in sorted(CALCULATORS.items()):
        prefer = COMPAT_CALCULATORS.get(k)
        is_primary = prefer is None
        if primary_only and not is_primary:
            continue
        row = dict(name=k, description=desc, category=cat, primary=is_primary)
        if prefer is not None:
            row["prefer"] = prefer
        rows.append(row)
    return rows
