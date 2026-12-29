# 复现年报变化研究

[English](panel.md) · [交互结果](changes.html#zh) · [来源登记](../artifacts/studies/cn-expansion-sources.csv)

备齐登记的 93 份 PDF，使用 Poppler pdftotext（已验证 26.12.0）运行 `python -m src.quant_alternative_data panel-study "$PDF_DIRECTORY"`。文件名须以 .pdf 结尾。程序逐份核验 SHA-256，只比较登记为原始版本的 90 份报告，要求每年凑齐 30 家公司的相邻两期报告。即使早期公告后来标为取消，这里仍按初版研究措辞，排除更正版。结果不能还原当时投资者可取得的版本。

比较 2023 至 2024、2024 至 2025 两段期间每万汉字的提及次数，参见[词组规则](../src/quant_alternative_data/processing/cn_text.py)和[相似度算法](../src/quant_alternative_data/processing/annual_change.py)。相似度不反映纯数字变动。样本用于探索，未作为独立验证集。

正式回放使用带处理完成时间的 [processed_snapshot](annual-review.zh-CN.md)。下方两个时间的检查仅用于诊断。

另做时点检验时，向 [snapshot](../src/quant_alternative_data/evaluation/pit_panel.py) 传入经核实的发布时间和接收时间，两者必须都早于截止时点，不能用财年代替。[仓位接口](../src/quant_alternative_data/evaluation/engine_bridge.py) 输出 sizing_request.v1，用于只做多的合成示例，不提交订单。[测试用例](../tests/test_engine_bridge.py) 在 quant-backtest-engine v0.2.0-alpha.1 得到 99 股和预计剩余 9.01 元，未生成真实持仓。

## 其他市场

- [台股每日重大讯息](https://openapi.twse.com.tw/v1/opendata/t187ap04_L) 可用 `python -m src.quant_alternative_data tw-daily "$OUTPUT"` 采集。每次保留来源指纹和 SQLite 索引。去除首尾空格并统一时间格式后按内容去重，措辞变更保留新记录。漏采一天可能产生缺口。
- 离线核对已有档案时运行 `python -B -m src.quant_alternative_data tw-audit "$OUTPUT"`。[核对程序](../src/quant_alternative_data/collection/tw_audit.py)只读 SQLite，逐批核对原文指纹、去重成员、首次收取时间和新增数。按台北时间分列收取时刻、出表日和发言日。缺少出表日只说明本地没有该日记录。
- 每份已保存的[公开资讯观测站](https://mopsov.twse.com.tw/mops/web/ajax_t05st02)网页可追加一组 `--history 2026-12-27 "$SAVED_HTML"`。只取指定发言日期的上市公司表单，按公司代码、时间和去除空白的标题比对。查看字符解码前后的匹配数，以及多条消息共用一个比对键的次数。匹配不能证明正文相同或当时已经收到。命令通过时仍可能报告缺口。样本为空或无法读取时，覆盖情况未知。核对过程不联网，不补写收取记录。
- [港交所标题检索](https://www1.hkexnews.hk/search/titlesearch.xhtml?lang=en) 用于人工复核，未接入授权数据流。
- [日本 EDINET](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf) 与[韩国 OpenDART](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001) 的计划查询需要 API 密钥。 [韩国盈利研究](kr-cash.zh-CN.md)使用另行归档的英文版批量文件。[日股时点核对](jp-ledger.zh-CN.md)使用 3,652 天的存档目录和 99 套年报原件。
