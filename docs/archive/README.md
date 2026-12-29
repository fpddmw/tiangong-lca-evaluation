# 历史版本索引

日常使用看[工作台指南](../workbench.md)，复核前确认[评测器、协议与量表](../../evaluation/versions.py)。本页只供维护和事后复核。历史版本含旧分和试验答案，不分发给独立评审者。

| 需要的资料 | 固定版本 |
|---|---|
| 四套公开评测报告、原证与决策链 | [发布版 b07ddbe](https://github.com/fpddmw/tiangong-lca-evaluation/tree/b07ddbebbeacb57571edd05c7a40af068e3a49d7/reports) |
| 项目早期方法规范与逐项依据 | [标准注册表中 LOCAL 引用的原件 84d342e](https://github.com/fpddmw/tiangong-lca-evaluation/tree/84d342e7f47a390bcd108a94f807683d36b0cc1e/docs/reference) |
| 旧版 v8 方法评测实现 | [切换到 v9 前的 ffd85ee](https://github.com/fpddmw/tiangong-lca-evaluation/tree/ffd85ee957523681c3df4d2dadb21081665dd922/evaluation/benchmark) |
| v9 施工、交接与验收记录 | [定版时的文档 e358197](https://github.com/fpddmw/tiangong-lca-evaluation/tree/e3581972b3464613f0291979f28423fe817e669e/docs) |

以后更新时，现行说明原地修订。需要保留的旧稿、验收材料和已发布报告，在上表记录原提交与路径，避免在源码中再存整套副本。变更研究口径时同步更新[决策记录](../methodology.md#adr)与[实现对照](../methodology.md#gaps)，复核旧版时沿用旧量表和证据。

有完整 Git 历史时，可以直接读原稿或导出历史报告。下面的源码包只含当前提交，适合不需要历史记录的交接。

```sh
git show e358197:docs/layer3-v9-acceptance.md
git show 84d342e:docs/reference/企业多产品生命周期数据科学评价方法与指标规范.md
out="$(mktemp -d)"
git archive --format=zip -o "$out/reports.zip" b07ddbe reports/
git archive --format=zip --prefix=evaluation/ -o "$out/evaluation-$(git rev-parse --short HEAD).zip" HEAD
printf '%s\n' "$out"
```

历史报告包括正泰电气、天合光能和两套合成案例。保留原始评价口径。新生成的报告与研究材料按[隔离要求](../../AGENTS.md)单独存放。
