# 导入公告索引

[English](filings.md)

在仓库根目录运行。将 RAW 指向输入目录，OUT 指向仓库外新建的任务目录。只传入查询结果页。示例按六位证券代码命名巨潮文件，按发行人分目录保存 SEC 文件。

```sh
python -m src.quant_alternative_data.filings "$OUT/index.sqlite" "$RAW"/cn/[0-9][0-9][0-9][0-9][0-9][0-9].json
python -m src.quant_alternative_data.filings "$OUT/index.sqlite" --cik 2488 "$RAW"/sec/2488/*.json
```

巨潮支持 announcements 原始响应和项目的 query/items 归档。SEC 支持 submissions 近期和历史文件，收录 10-K、10-Q、8-K 及其 /A 修订版。部分历史文件没有内嵌 CIK，导入前需对照发行人的文件列表核实归属。

每页独立提交。遇到冲突时核查输入后重新运行，同一来源下内容相同的文件会跳过。用 source 和 id 将 receipts 与 filings 关联，用 source 和 digest 关联 pages，可追溯证券代码和原始文件的 SHA-256。保留原件，解析规则变更后用新数据库重建。

此步骤不下载正文，也不保证已取齐分页。标题提示无法证明修订关系。仅凭公告时间或 SEC 接收时间无法确认可交易时点。
