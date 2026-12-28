# 研发占比升了，公司就花得更多吗？

[English](annual-accounts.md) · [查看公司账目](spending.html?company=lenovo&year=2024#zh) · [A 股和美股的市场检验](rd-markets.zh-CN.md)

联想连续两年提高了研发费用率，背后的原因不同。2023 年 3 月结账的财年，研发费增加，收入下降。到 2024 年 3 月，两项都降了，随后一年收入又回升。只看研发费用率，会把这两年归为一类。

| 3 月结账 | 研发费同比 | 收入同比 | 研发费用率变化（百分点） | 次年收入增速 |
| --- | ---: | ---: | ---: | ---: |
| [2023 年](spending.html?company=lenovo&year=2023#zh) | +5.88% | −13.50% | +0.649 | −8.21% |
| [2024 年](spending.html?company=lenovo&year=2024#zh) | −7.64% | −8.21% | +0.022 | +21.48% |

可以从[联想年报库](https://investor.lenovo.com/sc/publications/reports.php)查原件。2023、2024、2025 年 3 月结账的中文年报，合并损益表在交易所存档 PDF 的第 186、173、173 页。金额单位为千美元。报告公布时，下一个财年已经开始。这里回看经营结果，未计算持股收益。

## 把研发和收入分开算

用 D 表示研发金额，S 表示收入，下标 0 和 1 分别是上一年和所选年。各项变动乘以 100，单位就是百分点。

- 先换研发。研发变化带来的影响是 (D₁ − D₀) / S₀。再换收入，影响是 D₁ × (1 / S₁ − 1 / S₀)。
- 先换收入。收入变化带来的影响是 D₀ × (1 / S₁ − 1 / S₀)。再换研发，影响是 (D₁ − D₀) / S₁。

两种顺序的合计都是 D₁ / S₁ − D₀ / S₀。占比上升时，只有两种算法中同一项都超过涨幅的一半，才把它列为主要原因。用未取整的数判断。只要有一种算法得出两项相等，或者顺序一换结果就变，便不作判断。

一项的影响可以超过总涨幅，因为另一项会抵消它。[卡普空在 2020 年](spending.html?company=capcom&year=2020#zh)的收入下降 18.43%，研发投入下降 4.42%，研发占比上升 4.644 个百分点。单算收入下滑的影响，按两种顺序分别是 5.839 和 6.109 个百分点。这笔账只能说明比例怎么算出来，无法说明收入或研发为什么变动。

三年指标沿用 [A 股和美股比较的权重](rd-markets.zh-CN.md)。只合计同一家公司、同一口径下的连续三年。某种算法得到的数值高，不能据此认定企业经营更好。

## 先看原报把哪些钱算了进去

[卡普空 2022 年报告第 26 页](https://www.capcom.co.jp/ir/data/pdf/yuuka/2022/full/yuuka_2022_full_01.pdf#page=26)同时写了集团研发投入 298.62 亿日元和管理费用中的研发费 18.77 亿日元。前者含游戏内容开发，两笔数对应的收入都是 1,100.54 亿日元。[第 71 页附注](https://www.capcom.co.jp/ir/data/pdf/yuuka/2022/full/yuuka_2022_full_01.pdf#page=71)列的是小口径。[2023 年报告第 80 页](https://www.capcom.co.jp/ir/data/pdf/yuuka/2023/full/yuuka_2023_full_01.pdf#page=80)的上年比较数把制造费用也纳入了。本站先前只对照附注，漏看了当年原报里的集团投入。

[集团研发投入](spending.html?company=capcom&year=2022#zh)从 2021 年的 253.75 亿日元增长了 17.7%。换用上一年[管理费用中的研发费](spending.html?company=capcom&year=2021&view=admin#zh) 14.61 亿日元作起点，就会算出不真实的 20.44 倍。[历史对照](spending.html?company=capcom&year=2022&view=history#zh)保留附注的分界，不跨口径计算三年指标。管理费用中的研发费只核到 2022 年，之后不拿集团总数补空。

## 数据和复算

[当年报告表](../artifacts/studies/rd-annual.csv)收录八家公司 64 份公开报告，可比相邻年度共 56 对。[原对照表](../artifacts/studies/rd-disclosures.csv)保留 65 条出处，包含卡普空同一财年的另一条记录，部分取自后来披露的比较数。页面默认从每一年的当年报告取数，三年指标里的早期数字也按此办理。两套表分开查看。

- 年份按结账日标记。多数公司覆盖 2018 至 2025 年，卡普空从 2016 年开始。[网易](https://ir.netease.com/shareholder-services/investor-faqs)在港上市后的第一份年报覆盖 2020 年。[小米](https://ir.mi.com/corporate-information/company-profile)在 2018 年年中上市。全年金额可能包含上市前的月份。
- 日本有价证券报告书取提交日和 PDF 实际页码。港股取交易所发布路径中的日期、文件名及语种。公司网站上另一版本的页码可能不同。腾讯统一到百万元人民币，原文用亿元时按 100 倍换算。各家公司保留列报币种。
- 查找范围截至结账后第五个自然月的月底。不能据此推断首次发布日期或法定期限。年报与此前业绩公告仍可能存在差异。次年收入只供事后核对，最晚看到 2025 财年。
- 任天堂合计了制造等项目里的研发费用。东京电子和爱德万测试取销售及管理费用中的研发费。卡普空的集团投入可以包含未计入当期费用的支出。网易取净收入。不同口径之间不排名。
- 这八家公司在上一轮就已选定，部分结果事先已知。市场检验还要核实历史上市名单、主体沿革、可比范围和数据使用权，并另留验证样本。

在仓库根目录使用 Python 3.11 及以上版本、Java 21、Maven 和 Node 离线复算。

```sh
python -B -m src.quant_alternative_data rd-cases | cmp - docs/rd-cases.mjs
python -B -m src.quant_alternative_data rd-annual | cmp - docs/rd-annual.mjs
python -B -m src.quant_alternative_data rd-annual --summary
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar rd-annual artifacts/studies/rd-annual.csv |
  python -B -m src.quant_alternative_data rd-annual --verify -
python -B -m unittest tests.test_rd_annual
node --test tests/rd-annual.test.mjs tests/rd-markets.test.mjs
```

[Python](../src/quant_alternative_data/evaluation/rd_annual.py)核对公司顺序、日期、单位、当年出处和原对照表的金额。[Java](../src/java/src/main/java/filings/rd/AnnualAudit.java)从同一份金额表复算各项比值，用两年比值的精确中点判断主次。须逐行核对 64 条记录，缺失位置和分类一致，各数值绝对误差不超过 1e-12。程序能核实算术，原报抄录仍需另一位读者复核。

已有港股本地公告目录时，可以[另行筛查标题](java-audit.zh-CN.md)。标题和日期都符合要求、连续四年有记录，只能帮助定位需要阅读的报告。目录不提供报表金额。
