# 补年报前先查覆盖范围

[English](market-queue.md) · [工具比较](reuse.zh-CN.md) · [SEC 小批补缺](sec-batch.zh-CN.md)

把 TASK 设为归档盘上 Git 仓库之外的任务目录绝对路径。第一条命令需要两个压缩包及回执，后两条另需一份私有队列。命令均离线运行，不下载、不排程、不发布。省略 `--language zh` 可生成英文页。

```sh
python -B -m src.quant_alternative_data sec-bulk "$TASK" "$TASK/pass"
python -B -m src.quant_alternative_data market-queue "$TASK/queue.csv" --language zh > "$TASK/board.zh-CN.html"
python -B -m src.quant_alternative_data market-queue "$TASK/queue.csv" --next cn-pdf --limit 20
```

## 美股年末资产

保留 [SEC 官方批量包](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)原件。收到 `submissions.zip` 和 `companyfacts.zip` 时，将扩展名换成 `.meta`，分别保存同名 JSON 回执。字段为 `url`（SEC daily-index 下的完整地址，依次位于 `bulkdata/` 和 `xbrl/`）、`bytes`（整数）、`sha256`（小写十六进制）和 `received_at`（带时区偏移的 ISO 8601 时间）。另记来源修改时间。每次使用新输出目录，在里面放置 STOP 文件可在主体之间中断。运行成功且生成 `summary.json` 后才使用 `coverage.csv`。

从 CompanyFacts 文件名出发，核对内部主体编号。在近期和历史申报中查找报告期结束于 2016 至 2025 年、申报日晚于期末的 10-K。按申报编号、期末日和申报日匹配 us-gaap Assets，要求同一时点只有一个不同的美元金额且为正。同一自然年结束的原报有多份时转复核。禁止用 10-K/A 补缺。汇总另计没有申报行的主体排除项。联合申报可能共用编号。匹配只能证明快照里有这一项，全文、历史可得性和入样资格还需分别核实。十年齐全的条件会漏掉部分新股和中途退出的公司。

[两种统计的区别](sec-joint.zh-CN.md)在于匹配条件。九个申报编号都能给两家申报人配上正资产金额。现金流研究只查是否共用编号，不要求第二家公司配上资产，查到 148 家候选公司。

## 私有队列

按优先顺序准备 UTF-8 CSV，表头为 `lane,item,state`。同一类别内标识唯一，限 1 至 80 个 ASCII 字母、数字、点、下划线或连字符，以字母或数字开头。A 股年报缺口用 `cn-pdf`，美股申报行用 `us-asset`，港股候选标题用 `hk-title`，日本本土上市主体用 `jp-directory`，公司官网原件用 `jp-source`。证据另存。已核对填 `checked`，待复核填 `review`，未处理填 `pending`，拒绝访问填 `blocked`。一项遇拒就暂停整个类别的提取，核实访问条件后才能修改状态。

页面按填入的状态汇总，时间取 CSV 最后修改时间（UTC）。各行单位不同，不能相加。`--next` 只打印待处理标识，默认 20 项，最多 200 项，不锁定任务，也不授予下载权限。
