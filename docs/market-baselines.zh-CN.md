# 供 X1 使用的纯行情基准

[English](market-baselines.md) · [待办 M1 与 M2](todo.zh-CN.md#x1-跨市场与跨资产检验)

已经用上本地涨跌之后，海外芯片股或铜价差还能改善预测吗？基准模型只用截止时刻前已收到的行情计算这两类信号。X1 可在此之上检验公司事件是否还有增量。

**附带数据全部为合成数据。** 标的、价格、交易时段、假日和数据缺陷均为虚构。M1 的关联是人为植入的，M2 没有植入关联，因此得分只用于检查代码，不能说明真实市场。

## 运行

需要 Python 3.11+、标准库和系统时区数据。在仓库根目录执行：

[配置归档路径](local-archive.zh-CN.md)

```sh
root=$(python3 -B -m src.quant_alternative_data archive path) || exit 1
mkdir -p "$root/tasks" || exit 1
run=$(mktemp -d "$root/tasks/market_baselines-XXXXXXXX") || exit 1
python3 -m src.quant_alternative_data synthetic "$run"
python3 -m src.quant_alternative_data baselines "$run"
python3 -m src.quant_alternative_data baselines "$run" --json
python3 -B -m unittest tests.test_market_baselines
```

`synthetic` 写出样例，`baselines` 打印对照结果。`--json` 另外列出每个信号所用的价格、时间、修订号和来源。

## 规则

| 事项 | 规则 |
|---|---|
| 可用时间 | `available_at` 严格早于截止时刻的价格才可使用。后来的更正不改变先前的决策。 |
| 盘前与盘中 | 盘前截止时刻早于当日本地首个时段开盘，盘中截止时刻介于首次开盘与最终收盘之间。两者分别评分。 |
| 计算窗口 | 只计上一本地收盘之后开盘的时段。基准价取此前最后一个已开盘时段的最终价格。本地长假因此会累计多个海外交易日。 |
| 已结束或进行中的时段 | 已结束的时段必须有 `close`。进行中的时段需要一笔不早于 `max_age_minutes` 的成交。 |
| 假日 | 没有新时段的市场记为 `no_new_session`，不记零收益，也不重复旧收益。日历未列出的日期记为 `calendar_gap`。 |
| M1 主题 | 本币收益的等权平均。任一成员缺失、过期或时间不明，整个主题都不输出。休市市场不参与平均，`members_used` 给出剩余数量。 |
| M2 价差 | 近月减远月的变动，除以近月基准价。夜盘记在其所属交易日。 |
| 换月 | 两端始终使用最新时段生效的同一对合约，不拼接不同合约的价格。映射未知、迟到或过期时不输出信号。 |

未输出的信号会保留原因：`missing`、`stale`、`undated`、`incomparable`、`calendar_gap`、`no_new_session` 或以 `roll_` 开头的状态。输入自相矛盾时程序直接报错。

## 对照

两个模型都用扩展窗口做最小二乘拟合，使用相同的决策和结果。

| 项目 | 盘前 | 盘中 |
|---|---|---|
| 基准输入 | 上一完整本地交易日的收益 | 前收盘至截止前最新价格的收益 |
| 增强输入 | 基准加信号 | 基准加信号 |
| 预测目标 | 首次开盘至最终收盘 | 截止后首笔成交至最终收盘 |

只有决策前已收到的结果才能用于训练。报告给出平均绝对误差、均方根误差、方向命中数，以及每类被排除决策的数量。

## X1 输入约定

版本为 `market-baselines/1`。提供四个 UTF-8 CSV 文件，列名和顺序须与下表一致，另附 `config.json`。时间采用带 UTC 偏移的 ISO 8601 格式。日历和截止时刻的偏移必须与所列市场时区相符。

| 文件 | 列 |
|---|---|
| `calendar.csv` | `market, timezone, trading_date, segment, status, open_at, close_at, source, source_version` |
| `observations.csv` | `instrument, contract, trading_date, segment, field, value, unit, basis, event_time, published_at, available_at, revision, source, source_version` |
| `rolls.csv` | `series, near, far, effective_from, effective_to, available_at, source, source_version` |
| `decisions.csv` | `decision_id, mode, trading_date, cutoff` |

- **日历。** 列出每个日期，包括周末。休市日占一行，时段为 `all`，状态为 `closed`，时间留空。有夜盘的市场须逐个交易日说明 `night` 是否开市。收盘集合竞价应包含在 `close_at` 之内。
- **行情。** `field` 取 `open`、`last` 或 `close`，`close` 表示一个时段的最终价格。`event_time` 是成交时间，`published_at` 是来源发布时间，`available_at` 是实际收到时间。未知时间留空，相应记录不参与计算。`value` 留空表示已知缺口。
- **可比价格。** `basis` 注明复权口径。计算收益的两端必须有相同的 `unit` 和 `basis`。股票的 `contract` 留空。
- **换月。** 生效日期按交易日填写，首尾均包含。每条映射应在近月合约到期前结束。
- **配置。** 填写 `dataset`、`synthetic`、`decision_market`、`max_age_minutes`、`min_train`、`instruments`（标的对应市场）和 `tasks`。每个任务包含 `name`、`kind` 和 `domestic`，`equity_theme` 另填 `members`，`futures_spread` 另填 `series`。生成的文件即完整示例。

X1 按 `task` 和 `decision_id` 连接 JSON 中的 `signals`。先核对 `contract_version` 和 `synthetic`，且只取 `status = ok` 的记录。事件数据须使用相同的截止时刻和 `tradable_from`。

## 局限

- 尚未收集真实价格、日历或换月表。事后下载不能证明价格当时何时可得。
- 日历视为事先已知。临时休市需要另行记录可用时间。
- 本地基准只用收益，未包含成交量、成本、汇率、涨跌停和换手。
- 本地收盘时已经开盘的海外时段不计入下一窗口，其剩余涨跌未被使用。
- 恰在截止时刻结束的海外时段，在收到收盘价之前记为 `missing`。
- M2 只覆盖同一交易所的一组跨期价差。加工价差、跨交易所价差、下一季毛利率和行业内排序仍待完成。
- 样例中的 15 分钟时效和 6 行预热仅作演示。
