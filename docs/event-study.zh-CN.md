# R3 事件可用时间核查

[English](event-study.md) · [待办](todo.zh-CN.md)

从 [Research Desk](https://github.com/runchengxie/research-desk/blob/main/docs/company-events.zh-CN.md) 带 --history 导出完整历史，不设截止时间或其他过滤。运行 `python3 -B -m src.quant_alternative_data event-study history.json calendar.json`，输入和结果保留在本地。模拟日历示例为 `{"market":"SSE","expected":["demo-01"],"calendar_start":"2026-02-01T00:00:00Z","opens":["2026-02-03T09:30:00+08:00"]}`。研究时需提供对应交易所和研究区间的完整授权日历。程序无法区分漏填的交易日与假日。

event-study.v1 按发布、观察和生效时间的最晚值，取严格晚于它的首次开盘。同次开盘前有多次更正时只取最后可用版本。覆盖率按预期编号中至少有一个对齐样本的比例计算。缺失编号、时间缺失、修订次数、日末代理和日历外记录单列。分析前检查 delay_seconds 和 disputed。日末代理不入样，旧导出另存以复查删除。

核查覆盖率后再用 `--forecasts predictions.json`。数组每行含 id、version、sha256，带时区的 trained、forecast、outcome 和有限数值 actual、baseline、augmented。预测在训练后，不能早于观察，必须早于开盘，结果晚于开盘。MAE 降幅为正仅说明所给配对的绝对误差变小。冻结模型、结果、样本选择和日历须另核。合成测试不能证明投资效果、行业覆盖或十年历史。

采集独立维护。[SEC](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) 要求标识和总量限速，已有单客户端一秒间隔不能协调多台机器。[巨潮](https://www.cninfo.com.cn/) 索引工具遇到拒绝访问或 Retry-After 时停止。未确认通用批量采集或再分发许可。仅使用获准保存的数据。
