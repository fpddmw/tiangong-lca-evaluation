# 历史版本索引

日常使用看[工作台指南](../workbench.md)。本页只供维护和事后复核。历史版本含旧分和试验答案，不分发给独立评审者。

| 需要的资料 | 固定版本 |
|---|---|
| 四套公开评测报告、原证与决策链 | [发布版 b07ddbe](https://github.com/fpddmw/tiangong-lca-evaluation/tree/b07ddbebbeacb57571edd05c7a40af068e3a49d7/reports) |
| 项目早期方法规范与逐项依据 | [标准注册表中 LOCAL 引用的原件 84d342e](https://github.com/fpddmw/tiangong-lca-evaluation/tree/84d342e7f47a390bcd108a94f807683d36b0cc1e/docs/reference) |
| 旧版 v8 方法评测实现 | [切换到 v9 前的 ffd85ee](https://github.com/fpddmw/tiangong-lca-evaluation/tree/ffd85ee957523681c3df4d2dadb21081665dd922/evaluation/benchmark) |
| v9 施工、交接与验收记录 | [定版时的文档 e358197](https://github.com/fpddmw/tiangong-lca-evaluation/tree/e3581972b3464613f0291979f28423fe817e669e/docs) |

完整 Git 历史中可直接查看旧稿，或将公开报告导出到单独目录，不必切换当前代码。以下命令只涉及已发布的文件。

```sh
git show e358197:docs/layer3-v9-acceptance.md
git show 84d342e:docs/reference/企业多产品生命周期数据科学评价方法与指标规范.md
out="$(mktemp -d)"
git archive --format=zip -o "$out/reports.zip" b07ddbe reports/
printf '%s\n' "$out/reports.zip"
```

历史报告包括正泰电气、天合光能和两套合成案例。保留原始评价口径。新生成的报告与研究材料按[隔离要求](../../AGENTS.md)单独存放。
