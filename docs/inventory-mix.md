# What filled the warehouse?

[简体中文](inventory-mix.zh-CN.md) · [Inspect each year](inventory-mix.html?company=advantest&year=2024#en) · [Sample and policy changes](inventory.md)

Materials and supplies accounted for over 80% of two successive increases in Advantest inventory. Sales fell 13.15% after the first and rose 60.27% after the second. The composition of stock alone tells us little about when customers will order.

## Four apparent successes

Across five companies and 40 reports for fiscal closes in 2018–25 we can calculate 33 changes, 27 with comparable subsequent results. Total inventory rose 19 times. We compare the signed change in finished goods with the combined change in materials and work in progress. The larger determines the column. There were no ties. All other items still count toward the total.

Each cell counts cases with higher sales and no decline in gross margin the following year over all qualifying cases. Closing days equal closing inventory divided by annual cost of sales times 365. Average days use the mean of opening and closing inventories instead. The middle rows start from the same 21 eligible comparisons.

|Additional condition when total inventory rose|Finished goods rose more|Inputs rose more|
|---|---:|---:|
|Closing days rose|4/4|4/11|
|Closing days rose, common sample|4/4|4/9|
|Average days rose, common sample|3/3|4/8|
|No test on days|4/6|6/13|

The first four were Tokyo Electron 2020, Lenovo 2021, Nintendo 2023 and Xiaomi 2024. The last row adds [Tokyo Electron 2019](inventory-mix.html?company=electron&year=2019&screen=amount#en) and [Xiaomi 2021](inventory-mix.html?company=xiaomi&year=2021&screen=amount#en). In both cases cost of sales grew faster than inventory. Sales and margins subsequently fell.

We spotted this pattern after seeing results. Adjacent years share reports. The next fiscal year had already begun at publication. Product mix and costs affect balances, so they cannot tell us how many units shipped. We did not test stock returns.

## Which business moved sales?

In the year to March 2024, finished goods at Advantest fell JPY 3.081 billion, materials and supplies rose 30.399 billion and work in progress rose 7.989 billion. Test systems sales fell 72.710 billion of a 73.684 billion group decline (98.7%). They accounted for 90.9% of the following increase. The [segment table](../artifacts/studies/advantest-orders.csv) retains intragroup eliminations.

Management cited weak smartphone demand and server investment in [2024, p. 48](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_82nd_jp.pdf#page=48), then stronger demand for high-performance chip and high-bandwidth memory testers in [2025, p. 46](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_83rd_jp.pdf#page=46). [Write-downs](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_83rd_jp.pdf#page=114) rose from JPY 7.347 to 17.712 billion. We cannot trace which items sold or lost value.

The [2022 report, p. 30](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_80th_jp.pdf#page=30) still lists orders and backlog. The following three reports omit them because customer investment plans can change quickly. We leave them missing and found no consistent shipment volume series.

## Check the notes

To compare individual balances and order disclosures by source page, [open the annual summaries in Research Desk](annual-evidence.md). Inventory and orders cannot establish how many units were delivered.

The [ledger](../artifacts/studies/inventory-notes.csv) follows the [original register](inventory.md) for currencies, units and one-based PDF pages. Tokyo Electron supplies three lines directly, with merchandise in finished goods. Nintendo retains a JPY 1–2 million rounding gap. Lenovo combines materials and work in progress and separates service parts. Its 2019 expense shows a dash. Subsequent unverified standalone amounts remain blank.

Xiaomi reports gross categories. Deduct the closing allowance once from the total. [2018, p. 269](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2021/07/27/4-59-41/2018%20AR.pdf#page=269) supplies the opening RMB 668,142 thousand. In seven years opening plus provision less transfers on sale equals closing. Two breakdowns use annual results announcements, [2021, p. 43](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2022/03/31/1-55-53/ANNUAL%20RESULTS%20ANNOUNCEMENT%20FOR%20THE%20YEAR%20ENDED%20DECEMBER%2031%2C%202021.pdf#page=43) (22 March 2022, expense on p. 40, transfer unavailable) and [2022, p. 38](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2023/03/24/7-36-47/HKEX-EPS_20230324_10644396_0.PDF#page=38) (24 March 2023, yuan converted to thousands). Annual expenses elsewhere are never deducted again from balances.

## Reproduce offline

~~~sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar inventory-mix \
  artifacts/studies/inventory.csv artifacts/studies/inventory-changes.csv \
  artifacts/studies/inventory-notes.csv artifacts/studies/advantest-orders.csv \
  | python3 -B -m src.quant_alternative_data inventory-mix --verify - \
  | cmp - docs/inventory-notes.mjs
python3 -B -m src.quant_alternative_data inventory-mix --summary
python3 -B -m unittest tests.test_inventory_mix
node tests/inventory-mix.test.mjs
~~~

[Java](../src/java/src/main/java/filings/inventory/InventoryMix.java) · [Python](../src/quant_alternative_data/evaluation/inventory_mix.py)
