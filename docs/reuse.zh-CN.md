# 研究工具复用记录

[English](reuse.md) · [十年研究](decade.zh-CN.md)

立项、进入新研究阶段、重大方法变更和刷新基准时，复查本地负责人和上游工具，记录依据再决定是否切换。没有新增定时联网任务。数据与模型权利另行核对。

## 2026 年 12 月 26 日

GitHub 仓库元数据显示下列项目均未归档。最近推送时间按 UTC 记录，只反映仓库活动。

| 项目 | 许可证及最近推送 | 决定与下一次核验 |
|---|---|---|
| [statsmodels](https://github.com/statsmodels/statsmodels) | BSD-3-Clause · 12 月 26 日 | 已用 0.15.0 的 OLS 配合 SciPy 1.18.0、NumPy 2.2.6 独立核算。改动后重查并列排名与结果缺失。 |
| [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) | Apache-2.0 · 12 月 23 日 | 可做分组对照，先对齐日期、退出缺价和分组规则。 |
| [Qlib](https://github.com/microsoft/qlib) | MIT · 12 月 9 日 | 可做滚动模型，待有按历史时点保存的面板后再评估。示例数据不能补出本项目缺失的时点。 |
| [Docling](https://github.com/docling-project/docling) | MIT · 12 月 26 日 | 已有[解析对照](parser-benchmark.zh-CN.md)。替换前先在 62 份重叠失败样本的同一批页面上比较。 |

本项目负责计算和来源核验。现有 quant-factor-observatory 负责发布审查后的因子汇总，quant-backtest-engine 负责模拟成交，global-market-research 独立核查行情存档。跨项目读取和展示不涉及实盘操作。
