# 复核历史结果

日常使用看[工作台指南](../workbench.md)。当前代码只运行[现行规则](../../evaluation/versions.py)。复核旧结果先看当时记录的 Git 提交、评测器版本、评审协议和量表摘要。已知原提交时优先用原提交。下表便于找回各阶段的工具。

| 要查的内容 | Git 版本 | 可以做什么 |
|---|---|---|
| L3 `/2`（13 档量表 `2.0`）历史归档 | 提交 `b07dcd5` | 只读复核既有 `lca-bench-method/2`（`.3/.7` 13 档）封存包、比较包与合表统计；旧分严禁换算至现行五档 `/3` |
| 本次精简前的完整工作台 | 本地标签 `checkpoint/evaluation-7.2`，提交 `01cf133` | 复核使用旧算子入口的 7.2 研究、历史 `/1` 封存包，查阅早期归档 |
| L2 的早期版本 | `8678774` 对应 7.1，`e67f5d2` 对应 7.0，`0d92ef9` 对应 v6 | 使用对应版本的 `bin/lca-eval verify` 核验离线报告。v5 设计见 `v5-baseline` |
| L3 早期实现 | `ffd85ee` 对应 v8，`e358197` 保留 `/1` 的[量表原文](https://github.com/fpddmw/tiangong-lca-evaluation/blob/e3581972b3464613f0291979f28423fe817e669e/.agents/skills/lca-benchmark/references/rubric-v1.0.md)和[合成试评](https://github.com/fpddmw/tiangong-lca-evaluation/tree/e3581972b3464613f0291979f28423fe817e669e/examples/layer3_pilot_experiments) | 按原口径查证。旧分不换算，不混入当前统计 |

## 在临时目录复现

从有完整 Git 历史的仓库根目录执行。下例使用精简前版本的合成演示。它会在临时目录里展开代码，当前分支和未提交的工作都留在原处。示例使用本仓已安装相同依赖的 Python 环境。

```sh
(
  set -eu
  export PYTHON="$PWD/.venv/bin/python"
  out="$(mktemp -d)"
  git archive --format=tar 01cf133 | tar -xf - -C "$out"
  cd "$out"
  export PYTHONPATH="$PWD"
  make demo-l3-v1
)
```

换用其他提交时，按该提交的 `requirements.txt` 准备环境，执行当时的命令。只拿到最新源码压缩包时没有 Git 历史，需要相应提交的单独导出包。`01cf133` 和上面的标签保存在本地，未推送。

Git 保留代码、量表和合成试件。真实复核还需要获准的原件、委托、封存包和必要的运行记录。只读核验旧结果，不扫描研究目录，不把旧分或验收答案发给盲评者。重新调用模型可能产生不同的判断。要按现行规则重评，另立研究并保留原件和原结论。

## 设计和公开报告

| 需要的资料 | 固定版本 |
|---|---|
| 四套公开评测报告、原证与决策链 | [发布版 b07ddbe](https://github.com/fpddmw/tiangong-lca-evaluation/tree/b07ddbebbeacb57571edd05c7a40af068e3a49d7/reports) |
| 项目早期方法规范与逐项依据 | [标准注册表中 LOCAL 引用的原件 84d342e](https://github.com/fpddmw/tiangong-lca-evaluation/tree/84d342e7f47a390bcd108a94f807683d36b0cc1e/docs/reference) |
| 旧版 v8 方法评测实现 | [切换到 v9 前的 ffd85ee](https://github.com/fpddmw/tiangong-lca-evaluation/tree/ffd85ee957523681c3df4d2dadb21081665dd922/evaluation/benchmark) |
| v9 施工、交接与验收记录 | [定版时的文档 e358197](https://github.com/fpddmw/tiangong-lca-evaluation/tree/e3581972b3464613f0291979f28423fe817e669e/docs) |

现行说明原地更新。旧稿、验收材料和已发布报告只记原提交与路径。变更研究口径时同步更新[决策记录](../methodology.md#adr)和[实现对照](../methodology.md#gaps)。研究材料按[隔离要求](../../AGENTS.md)单独保存。
