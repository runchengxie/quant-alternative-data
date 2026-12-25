# CN1 留出集：未见公司与双人盲审

[English](cn1.md) · [研究方案](rd.zh-CN.md) · [开发样本](pilot.zh-CN.md) · [研究待办](todo.zh-CN.md)

先固定十家公司和三个财年，再于 2026 年 12 月 24 日从巨潮资讯取得 2023 至 2025 年的 30 份年报。本地清单、文件指纹和两张空白复核表均通过校验。两位复核人均未提交标注。本次取得文件的时间不能证明历史可得性。

仓库文本和协议的指纹统一按 LF 换行计算。PDF 指纹仍按原始字节计算。

## 已冻结的内容

[protocol.json](../artifacts/cn1_holdout/protocol.json) 记录基线提交、解析器版本、规则文件及其指纹。其中任一文件改变，程序即停止。修改规则须另立协议版本，并换用新的未见样本。

| 选择 | 冻结值 |
|---|---|
| 候选范围 | [2023 年下半年行业分类](https://capco.org.cn/xhgg/hyfl/hyfljg/202404/20240403/j_2024040315552200017121310425305369.html)中大类 34 通用设备制造业的 244 家公司，2024 年 4 月 3 日发布 |
| 市场 | 深市 00 或 30 开头的代码，与开发样本一致 |
| 排除 | 20 家开发公司。步科股份（688160）另行列出，因为下文查证时读到了它的一项出货数据 |
| 财年 | 2023、2024、2025 |
| 抽样 | 对 `cn1-holdout-v1:<代码>` 计算 SHA-256，取最小的十家，不替换 |

[universe.csv](../artifacts/cn1_holdout/universe.csv) 提取自协议中注明链接和指纹的 PDF。留出公司的信息只读取了代码、简称和行业分类。采用较早的分类可减轻后来退市造成的偏差，但行业、市场和财年都是 2026 年选定的，不能据此得出历史交易结论。

## 运行

在仓库根目录使用 Python 3.11 以上版本。填写中的清单、PDF 和已完成的表单放在 Git 之外。

```sh
python3 -m src.quant_alternative_data holdout draw
python3 -m src.quant_alternative_data holdout manifest /path/to/manifest.csv
python3 -m src.quant_alternative_data holdout forms /path/to/manifest.csv /path/to/forms
python3 -m src.quant_alternative_data holdout reviews /path/to/manifest.csv /path/to/forms/review_A.csv /path/to/forms/review_B.csv
python3 -m src.quant_alternative_data holdout differences /path/to/manifest.csv /path/to/forms/review_A.csv /path/to/forms/review_B.csv
```

## 样本清单

从 [manifest_template.csv](../artifacts/cn1_holdout/manifest_template.csv) 开始填写。每家公司每个财年都要有一行，缺失的报告也要记录。抽样后不得换公司。

| 字段 | 含义 |
|---|---|
| code, year | 六位代码和财年 |
| status | `present` 有报告，`missing` 缺失 |
| revision | 原始版本为 1，每次更正另加一行，依次编号 |
| url, sha256 | 巨潮公告链接和文件指纹 |
| public_date | 该版本在中国的公开日期，须与链接中的日期一致 |
| observed_at | 本项目首次取得该版本或确认缺失的时间，须带时区 |
| missing_reason | `not_published` 未披露、`delisted` 退市、`not_found` 未找到、`access_failed` 无法访问、`unknown` 未知 |
| provenance | 找到报告或判定缺失所用的查询或页面 |
| protocol_sha256 | `draw` 输出的值 |

程序会拒绝开发公司及其公告和指纹、抽样以外的公司、缺少的财年、重复项、不连续的版本号，以及不合理或缺时区的时间。程序不打开链接或 PDF，因此无法证明链接、指纹和所填时间属实。

## 两份盲审表

`forms` 为两位复核人各生成一份表，顺序不同。清单由协调人保管，PDF 改以样本编号命名后分别交给复核人。表中没有代码、链接、收益、模型输出和对方的标注。PDF 本身仍有公司名称，因此没有对公司身份设盲。

复核人各自完成，只标注报告写明的内容。每个项目一行，复制起始行即可添加。

| 字段 | 可填内容 |
|---|---|
| reviewer, reviewed_at | 每行填写复核人自己的标识和实际时间，时间带时区 |
| table_found | `yes`、`no`、`unknown`。后两种情况项目字段留空，并在 note 说明 |
| project_name, item, page | 原文名称、序号（如有）和 PDF 页码 |
| stage | `plan` 计划、`development` 开发、`validation` 验证、`customer_acceptance` 客户验收、`pilot_production` 试产、`award` 中标、`batch_delivery` 批量交付、`terminated` 终止、`unknown` 未知 |
| delivery_evidence, delivery_page | `yes`、`no`、`unknown`。只有报告写明该项目已完成交付才填 yes，计划、送样和中标不算 |
| continuity | 与样本中上一财年相比：`same` 相同、`renamed` 改名、`no_followup` 无后续、`unknown` 未知。第一年填 unknown |
| note | 任一项为 unknown 时必填 |

有序号时填写正整数，没有则留空。每家公司最早可用的一期不能标为沿用或改名。

上一年的项目后来不再出现时，在较早的那一行填 `no_followup`。没有披露不等于终止，验证也不等于客户验收。

盲审使用原始版本。后来的更正保留在清单中，不覆盖原始版本。`reviews` 返回 `pending_review` 待复核、`invalid` 无效或 `complete_not_adjudicated` 已填完但未裁定。独立性始终为 `not_verified`，因为两个不同的名字不能证明两人各自独立完成。

## 汇川三个项目的公开证据

以下属于开发数据，不进入留出集。[七条线索](../artifacts/cn1/development/inovance_leads.csv)于 2026 年 12 月 24 日取得，均未经复核。

| 项目 | 最接近的公开表述 | 为何仍为未知 |
|---|---|---|
| 无框电机 | [2026 年半年报第 25 页](https://static.cninfo.com.cn/finalpage/2026-08-29/1225524610.PDF#page=25)：在人形整机厂小批量应用。[10 月 28 日记录第 1、3 页](https://static.cninfo.com.cn/finalpage/2026-10-28/1225635636.PDF#page=3)：电机、仿生臂等批量交付 | 均未点明高功率密度项目 |
| 直线执行器 | [7 月 27 日记录第 4 至 5 页](https://static.cninfo.com.cn/finalpage/2026-07-27/1225443567.PDF#page=5)：已推出产品 | 没有提到执行器交付 |
| 微型行星减速器 | 只有 2025 年报的项目条目，仍处开发阶段 | 未找到商业表述 |

10 月的记录预计全年订单及收入规模可达千万级。该数字合并了多种产品，也不是已确认收入。

**反例。** [9 月 18 日的一篇报道](https://www.ijiwei.com/n/1109996)称汇川无框力矩电机出货 11.36 万台，同比增长 422.90%。相同数字见于[步科股份半年报第 15 页](https://static.cninfo.com.cn/finalpage/2026-08-26/1225503327.PDF#page=15)，汇川半年报中没有。使用新闻前须回到公告核对主体。

检索范围为汇川 2025 年 4 月 7 日至 2026 年 11 月 30 日的 22 份投资者关系记录、2024 和 2025 年报，以及两年的半年报。文本提取会漏掉跨行的名称，未匹配不能证明没有相关表述。

## 协调人核对分歧

两人分别交表后，协调人运行 `holdout differences`。表格未完成或校验失败时 `comparison` 为空，不比较部分答案。结果只供协调人使用，不分发给标注者。

先查表格定位。两人都未找到表格的报告单列在 `both_report_no_table`，解释不同会进入队列。定位结果不同或均不确定时先复核原页。项目只按样本编号、去除首尾空白的项目名、序号和页码精确配对。改名、错页或单边记录均保留给人工处理。队列列出两份 CSV 的记录序号（表头算第 1 条），提示阶段、交付证据、交付页码、跨期连续性和备注的差异。

`matched_projects` 仅统计匹配成功的行对。双方同填未知时仍是未知。空队列不能证明答案正确或两人独立。协调人须回看原文，分别记录姓名、裁定时间、依据和仍未解决的问题，原表不改。

## 尚未完成

- 由两人独立复核，再比较并裁定分歧。
- 测量表格召回率、阶段准确率和交付误判。目前均未测量。
