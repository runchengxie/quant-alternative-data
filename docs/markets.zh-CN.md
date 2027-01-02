# 六市场披露研究

[English](markets.md) · [工程待办](engineering-todo.zh-CN.md) · [研究页面](https://runchengxie.com/quant-fundamental-research/#zh)

2026 年 12 月 24 日。当前可以比较文件取得情况与字段定义。各市场的披露周期、行业和样本量不同，暂不合并估计收益。

## A 股扩样

[原盲审](cn1.zh-CN.md)保留 10 家公司各 3 份年报，同一公司跨年记录需要一起看。即使 10 家全部通过，在发行人独立同分布的假设下，公司通过率的双侧 95% 精确区间下限也仅约 69%（0.025^(1/10)）。这只是样本量示例，实际复核待完成。

[新增名单](../artifacts/studies/cn-expansion-v1.json)沿用原行业表、深市范围和 2023 至 2025 财年，139 家中排除 10 家开发公司和 10 家原留出公司后，从剩余 119 家抽取 30 家。[逐份来源](../artifacts/studies/cn-expansion-sources.csv)覆盖 90 个公司年度，另存 002808 的 2023 年更新版、300152 的 2023 年更正版及 2024 年另一份同年报告，共 93 个文件。后者差异待核，不补抽。按公司分别报告提取、配对及交付证据的误判。扩样仍集中于通用设备行业，不能外推至全市场。

## 美股及其他四个市场

[美股公告索引](../artifacts/us1/announcements.csv)收录 2026 年 4 至 9 月 10 家半导体公司各两次发布。10 条有明确发布时刻，10 条留空。无时刻记录仅用美国东部时间当日零点排查日期错误，不据此回放。10 条保存了本地正文指纹和取得时间，两者均齐全的有 6 条。其余只有公开来源线索。公告页与 SEC 申报附件各有时间，不能互填。全部原件均为事后取得，在 10 月 1 日回放可见数为零。

以下每个市场只有一个来源核查案例。日期取所列文件的当地日期，不代表最早公开时刻。前三行是研发费用，最后一行是资本开支。m 表示百万，bn 表示十亿。

| 市场 | 文件 | 财年结束 | 文件日期 | 金额 |
|---|---|---|---|---|
| HK | [00981 · SMIC](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0326/2026032601294.pdf#page=23) | 2025-12-31 | 2026-03-26 | USD 773.634m |
| JP | [8035 · Tokyo Electron](https://www.tel.com/ir/library/report/l8gqgo00000000gl-att/fy25q4tanshin-e.pdf#page=10) | 2025-03-31 | 2025-04-30 | JPY 250,017m |
| KR | [000660 · SK hynix](https://englishdart.fss.or.kr/report/eng/viewer.do?rcpNo=20260317000635&dcmNo=11132576&eleId=15&offset=231259&length=27163&dtd=dart4.xsd) | 2025-12-31 | [2026-03-17](https://englishdart.fss.or.kr/dsbh001/main.do?rcpNo=20260317000635) | KRW 6,465,637m |
| TW | [2330 · TSMC](https://www.sec.gov/Archives/edgar/data/1046179/000104617926000008/a4q25presentatione.htm) | 2025-12-31 | [2026-01-15](https://www.sec.gov/Archives/edgar/data/1046179/000104617926000008/0001046179-26-000008-index.htm) | TWD 1,272.41bn |

SK 海力士另有资本化研发 266,890 百万韩元，合计 6,732,527 百万韩元。东京电子财年早九个月结束。程序已统一中芯国际 00981 和 688981，以及[金风科技](https://www.goldwind.com/data/uploads/bdc_content2026/41231606187666075648.pdf#page=28)的 002202 和 02208。仅核实这两对，其他发行人仍需提供统一编号。扩样前按历史时点核实上市、退市、存托凭证与行业映射。

[抽样程序](../src/quant_alternative_data/universe/sampling.py)接收市场、证券代码、统一发行人编号、行业和样本角色。开发和留出发行人跨市场排除。多地上市企业最多入选一次，可在符合条件的市场间调配，抽中概率可能较高。按市场和行业报告缺口。代码格式检查不能代替证券主表。下一步先建立港股和美股历史名单，再按当地披露规则检查日本、韩国和台湾。上述已读案例均应列为开发样本。

## 供应链对照

[台积电 1 月 15 日业绩会第 4 页](https://investor.tsmc.com/chinese/encrypt/files/encrypt_file/reports/2026-01/51d09df96cd89ac19d65af39032b038dc2896a24/TSMC%204Q25%20Transcript.pdf#page=4)给出 2026 年初始资本预算 520 亿至 560 亿美元。此处日期指业绩会，文字记录最早可得时刻未知。12 月才取得原件，七天事件窗口已经结束。预算不能证明具体供应商接单。

- [江丰电子募集说明书第 31 页](https://static.cninfo.com.cn/finalpage/2025-12-30/1224910358.PDF#page=31)将台积电列为有研亿金客户。这是同行陈述，有研新材不能用作无关联对照。
- [阿石创年报](https://disc.static.szse.cn/disc/disk03/finalpage/2026-04-28/ef4deee4-854c-4486-98b6-b978a6a12a58.PDF#page=28)披露台湾业务，不能排除相关敞口。
- [欧莱新材年报](https://static.cninfo.com.cn/finalpage/2026-04-18/1225123381.PDF#page=24)显示晶圆靶材仍涉及验证，业务成熟度与江丰不同，客户关系待核实。

暂未确认无关联对照。行情候选 [BaoStock](https://baostock.com/disclaimer) 的数据使用范围和除权处理待核，未导入价格。核实后需分别保存原始收盘价、复权因子、停牌标志及实际取得时间。

归档核验可在项目数据目录下创建独立的批次配置，指向含 verified-sources.json 的目录，按[本地归档说明](local-archive.zh-CN.md)以 --config 指定私有配置路径。

## 复现

```sh
python3 -B -m src.quant_alternative_data expansion
python3 -B -m src.quant_alternative_data announcements --as-of 2026-10-01T00:00:00Z
python3 -B -m unittest
```
