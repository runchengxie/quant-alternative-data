# 库存多了，次年收入和毛利率怎样了？

[English](inventory.md) · [切换五家公司](inventory.html#zh) · [对照经营现金流](cash-accounts.zh-CN.md)

库存金额和折算天数一起上升的 15 次里，次年收入增长了 11 次。其余 12 次里，收入增长了 5 次。换成毛利率，前一组有 10 次没降，占三分之二，后一组有 9 次没降，占四分之三。收入增长更常见，毛利率未必更稳。

[爱德万测试](inventory.html?company=advantest&year=2023#zh)两年都在加库存。截至 2023 年 3 月，库存从相当于 192 天的销售成本升到 256 天。随后一年收入下降 13.15%，毛利率下降 6.39 个百分点。到 2024 年 3 月，库存继续升到 310 天。[接下来一年](inventory.html?company=advantest&year=2024&metric=margin#zh)，收入增长 60.27%，毛利率提高 6.51 个百分点。看这两张报表，还分不清厂家为什么备货，也看不到每件货的成交价。

## 年报出来时，下一财年已经开始

从[已有的八家公司](annual-accounts.zh-CN.md)里选了五家制造企业，另外三家以内容或互联网平台为主。我们在 2026 年 12 月 28 日（UTC）补录存货等数字前定下主要比较方法。此前已看过这批公司的收入、研发和部分现金流，以下属于探索性研究。样本经过挑选，同一家公司的相邻年份还会用到同一份年报。

40 份报告按财年结束的年份标注。三家日本公司和联想都是 3 月结账，小米是 12 月。[原始登记表](../artifacts/studies/rd-annual.csv)列明当地公布日、原币种、单位、收入和申报标识。[存货表](../artifacts/studies/inventory.csv)补上当期合并报表的金额、从 1 开始的 PDF 页码和两家港股公司的报告网址。日本公司沿用原登记表网址。港股编号对应中文公告，页码对应公司网站的存档版。小米 2022 年用中文版，其余港股报告用英文版。网站目录上的上传日期不能当成公布日。网址变动时可查[联想](https://investor.lenovo.com/sc/publications/reports.php)或[小米](https://ir.mi.com/zh-hans/financial-information/annual-interim-reports)的年报目录。

对 2019 至 2024 财年的每次期末存货，用上一份年报判断变化，再从下一份年报核对收入和毛利率。每个年份都用当年原报的当期列。2018 年只提供起点，2025 年只提供最后一年的结果，不评价接下来一年的表现。没有使用 2026 财年的经营数字。次年业绩期有一部分发生在年报公布前，不能当作披露后整整一年的预测。本页没有用股票收益、交易所归档数据或旧财务快照作证据。[Thomas 和 Zhang（2002 年）](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=295247)研究了存货变化与未来回报。这里仅考察五家公司的经营表现，没有复现论文的投资组合。

## 逐项数一数

成本和存货都取正数。日本公司用百万日元，联想用千美元，小米用千元人民币。东京电子的资产负债表分三行列出商品和产成品、在产品、原材料和耗材，三项相加得到存货总额。另保留原报毛利。日本公司只列到百万日元，收入减成本与毛利最多相差一个单位。两家港股公司要求完全相等。

- 期末库存折算天数等于期末存货除以当年销售成本，再乘 365。这个数可以随生产和销售规模变化，不能据此推算某件货在仓库里放了多久。
- 库存金额和天数都要严格高于上年，才计入第一组。次年收入须严格增长，毛利率持平或上升均可。毛利率等于一减去销售成本占收入的比例。比较时不用四舍五入后的数字。
- 下表前四列的结果互不重叠。末列另看次年期末库存天数是否下降。第一组有 8 次收入增长且毛利率没降，其中 5 次库存天数也回落。其余组共有 4 次满足前两个条件，其中 2 次库存天数也回落。

| | 同时满足 | 仅收入增 | 仅毛利率未降 | 均不满足 | 天数降 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 金额和天数都升 | 8 | 3 | 2 | 2 | 8 |
| 仅金额升 | 2 | 0 | 0 | 2 | 0 |
| 仅天数升 | 0 | 0 | 1 | 0 | 1 |
| 两项都没升 | 2 | 1 | 4 | 0 | 2 |

### 会计政策变了怎么办

[四条政策记录](../artifacts/studies/inventory-changes.csv)分开处理。有的变更影响当年与上年，有的还会影响上一年和它次年的对照。两边都能比才纳入统计。无法比较时仍保留各年的原金额。

- [东京电子 2022 年报第 85 页](https://www.tel.co.jp/ir/library/fs/hq95qj00000007am-att/yuho59q4.pdf#page=85)说明设备与安装服务的收入确认方式有变。相对原口径，商品和产成品减少 135,496，在产品增加 16,906，收入增加 195,058，成本增加 88,084，单位都是百万日元。假设其他项不变，存货为 473,844 + 135,496 − 16,906 = 592,434，成本为 1,091,983 − 88,084 = 1,003,899。上年为 181.7 天，当年报告值为 158.4 天，按旧口径估算却是 215.4 天。估算仅用于解释，未用它补齐 [2021](inventory.html?company=electron&year=2021#zh) 和 2022 财年。
- [爱德万测试 2019 年报第 64 页](https://www.advantest.com/document/ja/investors/ir-library/report/IR_FinancialReport_77th_jp.pdf#page=64)写明存货减少 25.3 亿日元，没有给出准确的销售成本调整额，跳过 2019 财年。[任天堂 2022 年报第 52 页](https://www.nintendo.co.jp/ir/pdf/2022/security_q2203.pdf#page=52)和[联想 2019 年报第 191 页](https://doc.irasia.com/listco/hk/lenovo/annual/2019/ar2019.pdf#page=191)说明影响很小，相关年份仍保留。这里没有排除所有合并范围变化。
- [小米 2024 年报第 16 页](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2025/04/24/5-27-15/%E8%8B%B1%E6%96%87.pdf#page=16)披露智能电动汽车等创新业务收入为 328 亿元。集团数字无法单独反映手机需求或折扣。

### 换算法时，先把样本固定下来

用期初和期末存货的平均值代替期末存货，能算出 33 个年度值。比较相邻两年的平均库存天数，还要再多一份口径可比的往年报告。27 次中有 21 次可以同时用两种算法。只看这 21 次，按期末天数分组，第一组有 8/13 同时满足收入增长和毛利率没降，其他组有 2/8。改用平均库存天数，分别是 7/11 和 3/10。[联想](inventory.html?company=lenovo&year=2024&basis=average#zh)和[小米](inventory.html?company=xiaomi&year=2024&basis=average#zh)在 2023、2024 两个财年的天数方向都会翻转。2023 年两家存货金额都在下降，因此只有 2024 年的两次离开了第一组。

下表仍用期末天数。分子是次年收入增长且毛利率没降的次数。单独去掉小米 2019 财年，是为了避开上市当年的起点。这些小样本互有重叠，组间顺序相近，仍不足以确认交易信号。

| 去掉 | 两项都升 | 其余 |
| --- | ---: | ---: |
| 都保留 | 8 / 15 | 4 / 12 |
| 任天堂 | 7 / 13 | 2 / 8 |
| 东京电子 | 6 / 12 | 4 / 11 |
| 爱德万测试 | 6 / 11 | 3 / 11 |
| 联想 | 7 / 11 | 4 / 10 |
| 小米 | 6 / 13 | 3 / 8 |
| 小米 2019 财年 | 8 / 15 | 3 / 11 |

## 离线复算

在仓库根目录用 Java 21、Maven 和 Python 3.11 以上运行。Java 用整数交叉相乘，Python 用分数比较，并逐份核对当年登记表。空白位置必须一致，浮点结果的绝对误差不得超过 10⁻¹⁰。最后一段管道把核对后的模块与网页文件逐字节比较，不覆盖文件。

~~~sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar inventory \
  artifacts/studies/inventory.csv artifacts/studies/inventory-changes.csv \
  | python3 -B -m src.quant_alternative_data inventory --verify - \
  | cmp - docs/inventory-data.mjs
python3 -B -m src.quant_alternative_data inventory --summary
python3 -B -m unittest tests.test_inventory
node tests/inventory.test.mjs
~~~

[Java 源码](../src/java/src/main/java/filings/inventory/InventoryAudit.java) · [Python 源码](../src/quant_alternative_data/evaluation/inventory.py) · [复用记录](reuse.zh-CN.md) · [待办](todo.zh-CN.md)
