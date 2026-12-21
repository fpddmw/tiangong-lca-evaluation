"""Match independent flow lists and propagate one uncertain exchange at a time.

Sources are always frozen records. A type, unit or emission source is never guessed
from the spelling of a flow. Shared variables are varied together within an output.
"""

from collections import defaultdict
from math import fsum, isclose

from ..frozen import require
from ..native import number


def reviewed(r):
    """EPA Table 10. Classify documented independent *types*, not signatures."""
    refs = r.get("_refs") or r.get("refs")
    require(r.get("basis") and r.get("scope") and refs, "过程评审范围或记录不明")
    reviews = r["reviews"]
    require(isinstance(reviews, list), "需查明过程评审文件")
    types = set()
    third = set()
    for x in reviews:
        require(x["type"] and type(x["third_party"]) is bool and x["evidence"], "缺类型、独立性或记录")
        types.add(x["type"])
        if x["third_party"]:
            third.add(x["type"])
    require(reviews or r.get("searched"), "没有记录需查证范围")
    dqi = 1 if len(third) >= 2 else 2 if third and len(types) >= 2 else 3 if third else 4 if types else 5
    return dict(state="computed", dqi=dqi, types=sorted(types), independent=sorted(third), count=len(reviews))


def _resolve_port_cell(info, port):
    """Derive port identity, state ('linked' or 'elementary'), and matrix coordinate directly from native graph."""
    graph = info["graph"]
    matched = [
        p
        for p in graph.get("ports", [])
        if p["instance"] == port["instance"] and str(p["exchange"]) == str(port["exchange"])
    ]
    require(len(matched) == 1, "找不到唯一原生端口 " + port["instance"] + "/" + str(port["exchange"]))
    p = matched[0]
    if any(
        c["consumer"].get("instanceId") == port["instance"]
        and str(c["consumer"].get("exchangeId")) == str(port["exchange"])
        for c in graph.get("connections", [])
    ):
        return dict(identity=p.get("flow"), unit=p["unit"], state="linked")
    col_indices = [j for j, c in enumerate(graph.get("columns", [])) if c["instance"] == port["instance"]]
    require(len(col_indices) == 1, "找不到唯一编译列")
    j = col_indices[0]
    flow_id = p.get("flow")
    coords = []
    for i, inv_row in enumerate(info.get("inventory", [])):
        axis = inv_row.get("axis")
        axis_id = axis if isinstance(axis, str) else (axis.get("id") or axis.get("flowId") if isinstance(axis, dict) else None)
        if axis_id == flow_id and f"{i}/{j}" in graph.get("elementary", {}):
            coords.append([i, j])
    if len(coords) == 1:
        return dict(identity=flow_id, unit=p["unit"], state="elementary", coordinate=coords[0])
    return dict(identity=flow_id, unit=p["unit"], state="unlinked")


def _coefficients(model, case, port, rows):
    """Derivative to a proportional perturbation to this physical port (A or B)."""
    info = model["detail"]
    graph = info["graph"]
    port_key = port["instance"] + "/" + str(port["exchange"])
    if rows is not None and case in rows and "ports" in rows[case]:
        cell = rows[case]["ports"][port_key]
    else:
        cell = _resolve_port_cell(info, port)
    require(cell["identity"] and cell["unit"] == port["unit"], "端口身份或单位无法复核")
    amount = abs(number(port["amount"]))
    require(amount > 0, "零值交换不能用正支撑对数正态分布")
    if cell["state"] == "elementary":
        i, j = cell["coordinate"]
        b = graph["elementary"][f"{i}/{j}"]
        require(isclose(abs(b), amount, rel_tol=1e-9), "基本流与编译系数非一一对应")
        return (
            "B",
            i,
            j,
            {axis: b * graph["activity"][j] * cf for axis, cf in info["inventory"][i]["factors"].items()},
        )
    require(cell["state"] == "linked", "找不到可扰动的原生端口")
    links = [
        x
        for x in graph["connections"]
        if x["consumer"] == dict(instanceId=port["instance"], exchangeId=port["exchange"])
    ]
    require(len(links) == 1 and not graph["link_review"], "连接有争议或一个消费者对应多个供应端")
    lookup = {c["instance"]: i for i, c in enumerate(graph["columns"])}
    require(len(lookup) == len(graph["columns"]), "重复的编译列")
    i, j = lookup[links[0]["supplier"]["instanceId"]], lookup[port["instance"]]
    contributions = {}
    for axis, response in graph["influences"].items():
        candidates = [t for t in response["slopes"] if t["row"] == i and t["column"] == j]
        require(
            len(candidates) == 1 and isclose(abs(candidates[0]["coefficient"]), amount, rel_tol=1e-9),
            "端口汇总或归一化尚未独立对齐",
        )
        contributions[axis] = candidates[0]["log_slope"]
    return "A", i, j, contributions


def response(data, info, rows, result):
    """Keep a conditional sensitivity distinct from a joint prediction interval."""
    outputs, failures = {}, {}
    places = defaultdict(list)
    for port in info["ports"]:
        places[port["case"]].append(port)
    if not places:
        failures["unbound"] = "缺少使用位置"
    for case, ports in places.items():
        try:
            model = data["models"][case]
            coords = set()
            combined = defaultdict(list)
            for port in ports:
                kind, i, j, slopes = _coefficients(model, case, port, rows)
                require((kind, i, j) not in coords, "交换端口重复占用编译系数")
                coords.add((kind, i, j))
                for axis, v in slopes.items():
                    combined[axis].append(v)
            require(combined.keys() == model["panels"].keys(), "未覆盖全部计算类别")
            median = result["median"]
            delta = [v / median - 1 for v in result["central_95"]]
            out = {}
            for axis, vs in combined.items():
                base = model["panels"][axis]["net"]
                slope = fsum(vs)
                out[axis] = dict(
                    baseline=base,
                    log_slope=slope,
                    response_95=sorted(base + d * slope for d in delta),
                    relative_impact=slope / base if base else None,
                )
            outputs[case] = dict(axes=out, cells=sorted([list(x) for x in coords]))
        except (ValueError, ArithmeticError, KeyError, TypeError, IndexError) as exc:
            failures[case] = str(exc)
    return dict(
        outputs=outputs,
        unresolved=failures,
        method="项目条件敏感性。固定其他输入，按该交换的中央 95% 分位在已交付基线作一阶响应。多位置同动，不代表联合结果区间。",
    )
