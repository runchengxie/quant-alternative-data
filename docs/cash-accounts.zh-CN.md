# 库存少了，现金就多了吗？

[English](cash-accounts.md) · [逐年看现金流](cash.html?company=lenovo&year=2023#zh) · [全部研究](index.html?view=library#zh)

截至 2023 年 3 月的一年，联想的存货和应收等项目减少，释放了 65.95 亿美元。同期应付等项目减少，扣去 68.24 亿美元。三项合起来，占用了 2.28 亿美元。只看去库存，很容易漏算付款这一笔。

## 拿一份报表算一遍

用合并报表里从利润调到经营现金流的明细，保留原来的正负号。备货会占用现金，结清以前的欠款也可能占用现金。应收和应付的范围有时比赊销和赊购更广。报表里的调整数也不一定等于两个资产负债表日的余额之差。

[联想年报第 269 页](https://doc.irasia.com/listco/hk/lenovo/annual/2023/ar2023.pdf#page=269)按千美元列示。三项合计为 `1,876,067 + 4,719,419 − 6,823,593 = −228,107`。附注算到 3,934,656 就结束了。[第 190 页现金流量表](https://doc.irasia.com/listco/hk/lenovo/annual/2023/ar2023.pdf#page=190)还扣了已付利息 605,144 和所得税 528,110。图里的经营现金流净额用最后一行的 2,801,402。

其他调整等于经营现金流净额减去起点利润和上述三项调整。它包括其余各行、税息处理的差异和舍入差，单凭这个数无法判断原因。切到同比，程序先把相邻两份当年报告逐行相减，再四舍五入。合计从零画起。如果存货占用的钱比上一年少，同比图上也会显示为正。

## 哪些钱明年还能收到？

- [天健集团，2024 年 12 月](cash.html?company=tagen&year=2024&view=change#zh)。三项调整合计少了 54.88 亿元。同期经营现金流少了 59.57 亿元，按金额算，前者占后者的 92.1%。公司在[上一年](https://static.cninfo.com.cn/finalpage/2024-04-17/1219637253.PDF#page=28)提到地产项目回款增加，没有新增土地支出。[2025 年](https://static.cninfo.com.cn/finalpage/2026-04-21/1225126661.PDF#page=24)公司又提到收到约 2.51 亿元退税。当年的经营现金流净额只有 1.67 亿元。
- [任天堂，2025 年 3 月](cash.html?company=nintendo&year=2025&view=change#zh)。上一年存货减少，释放了 1,238.53 亿日元。这一年存货增加，占用了 3,338.37 亿日元。两者相差 4,576.90 亿日元，超过了经营现金流 4,500.28 亿日元的降幅。[公司还提到了缴税的影响](https://www.nintendo.co.jp/ir/pdf/2025/security_q2503.pdf#page=19)。要分清备货和积压，还得看货后来卖得怎么样。
- [德州仪器，2024 年 12 月](cash.html?company=txn&year=2024&view=change#zh)。存货仍然占用了 5.28 亿美元，上一年占用了 12.42 亿美元。仅这一项就让三项合计改善了 7.14 亿美元。全年经营现金流仍少了 1.02 亿美元。

## 用哪一年的数字？

研究者选了这四家公司，之前已经读过天健的报表。每年只取当年报告里的合并口径，保留原币种，逐家公司跟自己比。日期是年报发布日或提交日，可能晚于业绩公告。年份按结账日所在的日历年标注。展开后看到的次年数据当时尚未披露。研究截至 2025 年。

|公司|结账月与原单位|起点和科目范围|
|---|---|---|
|[联想集团](https://investor.lenovo.com/sc/publications/reports.php)|3 月，千美元|税前利润。应收等项目包括押金和预付款，应付等项目包括票据、拨备和应计费用。|
|天健集团|12 月，元|净利润。采用附注里的经营性应收和应付项目。2024 年第 177 页可单独核算，[第 91 页的表头疑问](reading.html?code=000090#zh)仍保留。|
|任天堂|3 月，百万日元|税前利润。销售应收、采购应付。缴税、收到的利息和股息另列。|
|德州仪器|12 月，百万美元|净利润。应付账款与应计费用合列，其他经营负债另列。|

PDF 从封面起算页码。联想采用英文版，页码与中文版有差别。德州仪器的链接打开整份 10-K，请按印刷页码找现金流量表。[数据表](../artifacts/studies/cash-accounts.csv)保留了各行的出处、日期、金额和文件编号。

|结账年|联想集团|天健集团|任天堂|德州仪器|
|---|---|---|---|---|
|2020|[187](https://doc.irasia.com/listco/hk/lenovo/annual/2020/ar2020.pdf#page=187) / [275](https://doc.irasia.com/listco/hk/lenovo/annual/2020/ar2020.pdf#page=275)|[173](https://static.cninfo.com.cn/finalpage/2021-04-13/1209678574.PDF#page=173)|[46](https://www.nintendo.co.jp/ir/pdf/2020/security_q2003.pdf#page=46)|[27](https://www.sec.gov/Archives/edgar/data/97476/000009747621000006/txn-20201231.htm)|
|2021|[180](https://doc.irasia.com/listco/hk/lenovo/annual/2021/ar2021.pdf#page=180) / [263](https://doc.irasia.com/listco/hk/lenovo/annual/2021/ar2021.pdf#page=263)|[190](https://static.cninfo.com.cn/finalpage/2022-04-16/1212941883.PDF#page=190)|[46](https://www.nintendo.co.jp/ir/pdf/2021/security_q2103.pdf#page=46)|[27](https://www.sec.gov/Archives/edgar/data/97476/000009747622000009/txn-20211231.htm)|
|2022|[178](https://doc.irasia.com/listco/hk/lenovo/annual/2022/ar2022.pdf#page=178) / [259](https://doc.irasia.com/listco/hk/lenovo/annual/2022/ar2022.pdf#page=259)|[179](https://static.cninfo.com.cn/finalpage/2023-04-14/1216405751.PDF#page=179) / [180](https://static.cninfo.com.cn/finalpage/2023-04-14/1216405751.PDF#page=180)|[47](https://www.nintendo.co.jp/ir/pdf/2022/security_q2203.pdf#page=47)|[27](https://www.sec.gov/Archives/edgar/data/97476/000009747623000007/txn-20221231.htm)|
|2023|[190](https://doc.irasia.com/listco/hk/lenovo/annual/2023/ar2023.pdf#page=190) / [269](https://doc.irasia.com/listco/hk/lenovo/annual/2023/ar2023.pdf#page=269)|[162](https://static.cninfo.com.cn/finalpage/2024-04-17/1219637253.PDF#page=162) / [163](https://static.cninfo.com.cn/finalpage/2024-04-17/1219637253.PDF#page=163)|[52](https://www.nintendo.co.jp/ir/pdf/2023/security_q2303.pdf#page=52)|[28](https://www.sec.gov/Archives/edgar/data/97476/000009747624000007/txn-20231231.htm)|
|2024|[177](https://doc.irasia.com/listco/hk/lenovo/annual/2024/ar2024.pdf#page=177) / [252](https://doc.irasia.com/listco/hk/lenovo/annual/2024/ar2024.pdf#page=252)|[177](https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF#page=177)|[54](https://www.nintendo.co.jp/ir/pdf/2024/security_q2403.pdf#page=54)|[28](https://www.sec.gov/Archives/edgar/data/97476/000009747625000007/txn-20241231.htm)|
|2025|[177](https://doc.irasia.com/listco/hk/lenovo/annual/2025/ar2025.pdf#page=177) / [252](https://doc.irasia.com/listco/hk/lenovo/annual/2025/ar2025.pdf#page=252)|[158](https://static.cninfo.com.cn/finalpage/2026-04-21/1225126661.PDF#page=158)|[59](https://www.nintendo.co.jp/ir/pdf/2025/security_q2503.pdf#page=59)|[30](https://www.sec.gov/Archives/edgar/data/97476/000009747626000059/txn-20251231.htm)|

为什么要保留当年原报？天健 2022 年原报的净利润是 1,970,665,376.65 元。[次年报告第 121 至 122 页](https://static.cninfo.com.cn/finalpage/2024-04-17/1219637253.PDF#page=121)列明执行《企业会计准则解释第 16 号》后的追溯调整。2022 年净利润调高了 2,039,994.50 元，递延所得税资产调整项恰好调低同样的金额。经营现金流仍是 −1,454,597,306.94 元。单独换掉净利润这一行，就会算错。

## 怎么复算？

~~~sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar cash-accounts artifacts/studies/cash-accounts.csv | cmp - docs/cash-accounts.mjs
python -B -m unittest tests.test_cash_accounts
node --test tests/cash-accounts.test.mjs
~~~

[Java](../src/java/src/main/java/filings/cash/CashAccounts.java)把人民币换算成整数分，其余数值保留原表单位。[Python](../tests/test_cash_accounts.py)用 Decimal 复算，包括联想六年的利息和所得税扣减。计算通过只能说明算术一致，仍需第二位读者对着原报独立核对抄录。

[Barth、Cram 和 Nelson（2001）](https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows)研究了拆开这些科目对预测未来现金流有没有帮助。每年四家公司不足以回答这个问题，也不能据此推断股票收益。我们用更多沪深和美股公司[另做了预测检验](cash-forecast.zh-CN.md)。另见[研发研究](annual-accounts.zh-CN.md)和[现金流与盈利预测](decade.zh-CN.md)。
