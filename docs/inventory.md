# When inventory rose, did sales and gross margin follow?

[简体中文](inventory.zh-CN.md) · [Compare all five companies](inventory.html#en) · [Operating cash](cash-accounts.md)

In 15 cases, inventory rose both in money terms and in days of cost. Sales grew the following year in 11 of them. In the remaining 12 comparisons, sales grew five times. Gross margin held in 10 of 15 versus nine of 12. Faster sales do not guarantee better margins.

[Advantest](inventory.html?company=advantest&year=2023#en) illustrates the uncertainty. At the March 2023 close, inventory equaled 256 days of that year’s cost of sales, up from 192. Sales then fell 13.15% and gross margin lost 6.39 percentage points. At the March 2024 close, inventory had reached 310 days. [The next year](inventory.html?company=advantest&year=2024&metric=margin#en), sales rose 60.27% and margin gained 6.51 points. Neither pair identifies the cause of the build or the price paid for individual items.

## What was known and when

We chose five manufacturers from [eight existing histories](annual-accounts.md), leaving out three businesses focused on content or online platforms. We set the main comparison before collecting these additional items on 28 December 2026 UTC. We had already seen sales, R&D and some cash flow figures. This is exploratory work. The examples are selected companies and adjacent years share observations.

Each of the 40 reports covers the year ending in March for the three Japanese companies and Lenovo, and December for Xiaomi. Use the calendar year of the fiscal close. The [original register](../artifacts/studies/rd-annual.csv) supplies the local public date, currency, unit, sales and filing identifier. The [inventory table](../artifacts/studies/inventory.csv) adds the original consolidated amounts, one-based PDF pages and issuer copies for the two Hong Kong listings. The Japanese report URL comes from the register. Hong Kong filing numbers identify the Chinese disclosure. Read the matching issuer edition for the indicated pages, usually in English, with Xiaomi 2022 in Chinese. A mirror’s upload directory cannot establish publication time. If a link changes, consult the [Lenovo](https://investor.lenovo.com/en/publications/reports.php) or [Xiaomi](https://ir.mi.com/financial-information/annual-interim-reports) archive.

For each fiscal close in 2019–24, compare with the previous original. Then read the outcome in the next original. The next fiscal year had already started when the report became public. The first close in 2018 supplies a baseline. The last close in 2025 supplies outcomes but gets no score. No 2026 operating results enter. We use no returns, exchange archives or historical vendor snapshots as evidence here. [Thomas and Zhang (2002)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=295247) studied inventory and future returns. We examine operating results at five companies, with no claim to reproduce their portfolio tests.

## Count each outcome

Use reported positive costs and inventory, in millions of yen, thousands of US dollars for Lenovo and thousands of yuan for Xiaomi. Tokyo Electron shows three lines. Sum merchandise and finished goods, work in progress, and materials and supplies. Keep printed gross profit. The difference from sales less cost may be one million yen because of presentation precision. For the two Hong Kong companies require exact agreement.

- Closing days equal 365 times closing inventory divided by annual cost of sales. This scales inventory by the flow of costs. It does not date the contents of the warehouse.
- A build requires both an increase in inventory and a strictly higher number of closing days. Compare ratios before rounding. The outcome requires higher sales and a gross margin at least as high. Gross margin is one minus cost of sales divided by sales.
- The first four columns separate the possible outcomes. The last counts a decline in closing days and overlaps the others. Of the eight builds followed by growth with stable or higher margin, only five also saw days fall. The corresponding count for the other cases was two of four.

| | Both | Sales only | Margin only | Neither | Days fell |
| --- | ---: | ---: | ---: | ---: | ---: |
| Both up | 8 | 3 | 2 | 2 | 8 |
| Amount only | 2 | 0 | 0 | 2 | 0 |
| Days only | 0 | 0 | 1 | 0 | 1 |
| Neither up | 2 | 1 | 4 | 0 | 2 |

### When the accounting changed

Read the [four transition notes](../artifacts/studies/inventory-changes.csv). A reporting change can break the comparison leading into the new year or the comparison with next year. Count a case only if both comparisons are possible. Preserve each original value even when a comparison is unavailable.

- [Tokyo Electron, 2022, p. 85](https://www.tel.co.jp/ir/library/fs/hq95qj00000007am-att/yuho59q4.pdf#page=85) changed how it recognized equipment and installation revenue. Relative to the former basis, merchandise and finished goods fell by 135,496, work in progress rose by 16,906, sales rose by 195,058 and costs rose by 88,084, all in JPY million. Holding other items fixed gives inventory of 473,844 + 135,496 − 16,906 = 592,434 and costs of 1,091,983 − 88,084 = 1,003,899. The result is 215.4 days instead of 158.4, compared with 181.7 a year earlier. This illustration never fills the two gaps for [2021](inventory.html?company=electron&year=2021#en) and 2022.
- [Advantest, 2019, p. 64](https://www.advantest.com/document/ja/investors/ir-library/report/IR_FinancialReport_77th_jp.pdf#page=64) reported a ¥2,530 million inventory reduction. It did not give an exact cost bridge. Exclude 2019. [Nintendo, 2022, p. 52](https://www.nintendo.co.jp/ir/pdf/2022/security_q2203.pdf#page=52) and [Lenovo, 2019, p. 191](https://doc.irasia.com/listco/hk/lenovo/annual/2019/ar2019.pdf#page=191) described small or immaterial effects. Retain these cases. These checks do not rule out all other changes in scope.
- [Xiaomi, 2024, p. 16](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2025/04/24/5-27-15/%E8%8B%B1%E6%96%87.pdf#page=16) attributed RMB 32.8 billion in revenue to smart EVs and other new initiatives. The consolidated results cannot isolate phone demand or discounting.

### Change the definition, keep the observations fixed

Using the average of opening and closing inventory in place of closing inventory gives 33 annual levels. A comparison of consecutive average levels also requires an additional earlier report on a compatible basis. Both directions can be computed for 21 of the 27 cases. On these 21 alone, eight of 13 builds and two of eight other cases met both conditions using closing days. With average days the counts are seven of 11 and three of 10. The direction changes in 2023 and 2024 at [Lenovo](inventory.html?company=lenovo&year=2024&basis=average#en) and [Xiaomi](inventory.html?company=xiaomi&year=2024&basis=average#en). Both firms’ inventory amounts fell in 2023, so only the two 2024 observations switch out of the build group.

The next table uses closing days throughout. The numerator counts higher sales with no decline in gross margin. Removing the 2019 Xiaomi comparison omits the baseline from its listing year. Similar ordering in these small overlapping samples cannot establish an investment signal.

| Exclude | Build | All others |
| --- | ---: | ---: |
| None | 8 / 15 | 4 / 12 |
| Nintendo | 7 / 13 | 2 / 8 |
| Tokyo Electron | 6 / 12 | 4 / 11 |
| Advantest | 6 / 11 | 3 / 11 |
| Lenovo | 7 / 11 | 4 / 10 |
| Xiaomi | 6 / 13 | 3 / 8 |
| Xiaomi 2019 | 8 / 15 | 3 / 11 |

## Reproduce offline

Run with Java 21, Maven and Python 3.11+ from the repository root. Java compares integer cross-products. Python uses rational numbers and checks each report against the dated register. Blank cells have to match. The tolerance for printed floating-point results is 10⁻¹⁰. The last pipe compares the verified module with the published file, without rewriting it.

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

[Java](../src/java/src/main/java/filings/inventory/InventoryAudit.java) · [Python](../src/quant_alternative_data/evaluation/inventory.py) · [Reuse review](reuse.md) · [Backlog](todo.md)
