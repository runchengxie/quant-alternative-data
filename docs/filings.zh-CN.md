# 导入公告索引

[English](filings.md)

在仓库根目录运行。将 RAW 指向输入目录，OUT 指向仓库外新建的任务目录。只传入查询结果页。示例按六位证券代码命名巨潮文件，按发行人分目录保存 SEC 文件。

```sh
python -m src.quant_alternative_data filings "$OUT/index.sqlite" "$RAW"/cn/[0-9][0-9][0-9][0-9][0-9][0-9].json
python -m src.quant_alternative_data filings "$OUT/index.sqlite" --cik 2488 "$RAW"/sec/2488/*.json
```

巨潮支持 announcements 原始响应和项目的 query/items 归档。SEC 支持 submissions 近期和历史文件，收录 10-K、10-Q、8-K 及其 /A 修订版。部分历史文件没有内嵌 CIK，导入前需对照发行人的文件列表核实归属。

每页独立提交。遇到冲突时核查输入后重新运行，同一来源下内容相同的文件会跳过。用 source 和 id 将 receipts 与 filings 关联，用 source 和 digest 关联 pages，可追溯证券代码和原始文件的 SHA-256。保留原件，解析规则变更后用新数据库重建。

此步骤不下载正文，也不保证已取齐分页。标题提示无法证明修订关系。仅凭公告时间或 SEC 接收时间无法确认可交易时点。

## 采集指定样本

运行 `python -m src.quant_alternative_data cn-queue DIAGNOSTIC STOCKS OUTPUT`，其中 STOCKS 为已保存的巨潮 stockList 文件。可选参数 `--pilot DIRECTORY` 先核验 2016 至 2025 年已采集的分页，再排除代码和机构编号都匹配的任务。核对 coverage.csv 后再把 issuers.txt 交给 cn_collect。目录只用于查询，无法证明历史归属。有完整分页时用 [classify_pages](annual-review.zh-CN.md) 核对简称和版本。只有解析行时用 `cn_versions.classify`，不猜测简称。对已核实的单条记录，调用 `cn_pdf.fetch(row, absolute_path)` 保存或核验 PDF 和回执。请求间留出间隔，遇到拒绝应停止，保留原件。

[美股股票池](../src/quant_alternative_data/universe/us_universe.py) 另需交易日历 CSV 和按当时可用信息构建的月度快照 JSONL。运行 `python -m src.quant_alternative_data us-universe --help` 查看格式。仅靠 SEC 文件无法还原这个面板。[因子检验](../src/quant_alternative_data/evaluation/factor_probe.py) 使用截止时点前的完整信号和另行提供的总收益率，计算单期高分组与低分组的收益差。两组都计成本，边界同分时平分权重。实际成交条件还需单独验证。

OUT 指向仓库外的空任务目录。ISSUERS 为 UTF-8 文本，每行填一个核对过的证券代码和巨潮 orgId，以空格分隔，无表头。DIAGNOSTIC 指向[月末股票池明细](universe.zh-CN.md)。最后一条命令只在通过 SEC_IDENTITY 私下设置获授权的联系名称和邮箱后运行。

```sh
python -m src.quant_alternative_data cn-collect --issuers "$ISSUERS" --start 2016-01-01 --end 2025-12-31 --output "$OUT/cn"
python -m src.quant_alternative_data filings "$OUT/cn.sqlite" "$OUT"/cn/*/page-*.json
python -m src.quant_alternative_data match-cn "$OUT/cn.sqlite" "$DIAGNOSTIC" "$OUT/matches.csv"
python -m src.quant_alternative_data sec-collect --cik 2488 --from-year 2016 --to-year 2025 --archive "$OUT/sec"
```

同一目录只运行一个写入进程。遇到访问限制就停止。相同参数和路径可续跑，需要刷新时另建目录。只导入采集完成的批次。SEC 保留与指定年份相交的整份索引文件，分析前须按申报日期筛选。这些命令不下载正文或行情。

匹配程序按代码和公告编号统计符合中文年报标题规则的记录，保留修订和取消记录。程序取公告日期（中国时间）之后的首个月末，核对该代码是否入选。这会使用公告日之后的信息，仅用于衡量覆盖。做因子检验前还需核查代码变更、版本关系及信号实际可用时点。缺少披露不能填零。
