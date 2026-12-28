# Does a higher R&D ratio mean more spending?

[简体中文](annual-accounts.zh-CN.md) · [Read the accounts](spending.html?company=lenovo&year=2024#en) · [Mainland China and US tests](rd-markets.md)

Lenovo’s R&D share rose for two different reasons. In the year to March 2023, spending rose while sales fell. In the year to March 2024, both fell. Sales then recovered. A rule based on the ratio alone would have treated both years alike.

| Year to March | R&D change | Sales change | Change in R&D / sales, percentage points | Following year’s sales growth |
| --- | ---: | ---: | ---: | ---: |
| [2023](spending.html?company=lenovo&year=2023#en) | +5.88% | −13.50% | +0.649 | −8.21% |
| [2024](spending.html?company=lenovo&year=2024#en) | −7.64% | −8.21% | +0.022 | +21.48% |

Read [Lenovo’s annual reports](https://investor.lenovo.com/en/publications/reports.php). In the Chinese exchange copies for the years ending in 2023, 2024 and 2025 the income statements are on PDF pages 186, 173 and 173. Amounts are in thousands of US dollars. These are retrospective examples. The following year had already begun by the time each report was filed. The exercise measures no investment return.

## Read both sides of the ratio

For each pair let D and S be R&D and sales. Subscripts 0 and 1 refer to the prior and current year. Multiply all ratio changes by 100 for percentage points.

- Change spending first. Its contribution is (D₁ − D₀) / S₀. Changing sales then contributes D₁ × (1 / S₁ − 1 / S₀).
- Change sales first. Its contribution is D₀ × (1 / S₁ − 1 / S₀). Changing spending then contributes (D₁ − D₀) / S₁.

Both totals equal D₁ / S₁ − D₀ / S₀. For an increase, name a main contributor only if it accounts for more than half in both orders, before rounding. A tie or disagreement stays unresolved. A positive contribution can exceed the total if the other term offsets it. For [Capcom in 2020](spending.html?company=capcom&year=2020#en) sales fell 18.43% and investment fell 4.42%. The ratio rose 4.644 points. The sales contribution was 5.839 or 6.109 points. The calculation is an accounting identity. It cannot identify what caused sales or spending to change.

The three-year calculation uses the [same weights](rd-markets.md) as the mainland and US comparison. Only the selected issuer, scope and consecutive fiscal years enter. The higher of the two weighted sums need not indicate a better business.

## Read the scope in the original

[Capcom’s 2022 report, PDF page 26](https://www.capcom.co.jp/ir/data/pdf/yuuka/2022/full/yuuka_2022_full_01.pdf#page=26) already reports ¥29,862 million of group investment including content and ¥1,877 million of administrative R&D. Both use the same ¥110,054 million of sales. The [expense note on page 71](https://www.capcom.co.jp/ir/data/pdf/yuuka/2022/full/yuuka_2022_full_01.pdf#page=71) gives the narrower figure. The [2023 note on page 80](https://www.capcom.co.jp/ir/data/pdf/yuuka/2023/full/yuuka_2023_full_01.pdf#page=80) includes manufacturing expenses in the prior-year comparison. The earlier comparison on this site overlooked the broad figure in the original.

[Group investment](spending.html?company=capcom&year=2022#en) rose 17.7% from ¥25,375 million in 2021. Starting with [administrative expense](spending.html?company=capcom&year=2021&view=admin#en) of ¥1,461 million instead would imply a spurious 20.44 times. The [historical comparison](spending.html?company=capcom&year=2022&view=history#en) marks the change and suspends three-year sums across the break. The administrative series ends in 2022. We do not infer the missing amounts from group totals.

## Data and reproducibility

The [annual table](../artifacts/studies/rd-annual.csv) has 64 public filings and 56 adjacent pairs in eight selected companies. The [earlier table](../artifacts/studies/rd-disclosures.csv) retains 65 source entries including a second reading for Capcom. It can use a later comparative. The default annual series takes each year from its own filing, including the first available year in every three-year sum. Keep these selections separate.

- Years mean closing years. Most series cover 2018–25. Capcom starts in 2016. [NetEase](https://ir.netease.com/shareholder-services/investor-faqs) starts in 2020 after its Hong Kong listing. [Xiaomi](https://ir.mi.com/corporate-information/company-profile) listed partway through 2018. An annual amount can include months before listing.
- Japanese securities reports use the filing date and the physical PDF page. Hong Kong uses the date in the exchange publication path and the filename, including language. The company libraries may use different pagination. For Tencent the unit is millions of yuan, including conversion from hundreds of millions where stated. Retain the reporting currency for each company.
- Time from year-end to the end of the fifth following calendar month is a search filter. It establishes neither the first public release nor a legal deadline. A dated report may still reflect changes made since an earnings announcement. Subsequent income is visible only in hindsight through FY2025.
- Nintendo includes manufacturing costs. Tokyo Electron and Advantest use selling, general and administrative R&D. Capcom’s investment can include items outside expensed R&D. NetEase uses net revenues. Avoid ranking these accounting definitions against each other.
- We chose these eight companies in the earlier exercise and had already seen some of the figures. A wider study needs historical membership, stable issuer identities, comparably defined amounts, data rights and a separate validation sample.

Run these checks offline from the repository root with Python 3.11+, Java 21, Maven and Node.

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

[Python](../src/quant_alternative_data/evaluation/rd_annual.py) checks issuer order, dates, units, original references and amounts against the earlier register. [Java](../src/java/src/main/java/filings/rd/AnnualAudit.java) calculates the ratios from the same amounts and compares each intermediate ratio with the exact midpoint. The final check expects 64 rows, the same missing fields and decisions, and absolute numerical differences no larger than 1e-12. Agreement tests the arithmetic. A second reader should still confirm the source transcription.

For a local Hong Kong index, [screen document labels separately](java-audit.md). A passing title and a four-year sequence only identify filings worth reading. They supply no financial amounts.
