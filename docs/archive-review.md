# Which filings should we check first?

[简体中文](archive-review.zh-CN.md) · [Engineering backlog](engineering-todo.md) · [Historical sample](research-panel.md)

This review predates the recovery of one file. See the [updated dates and counts](filing-review.md).

Review dated 27 December 2026. Of the 1,744 codes archived for FY2025, the local security snapshot matches 1,657 in Shenzhen, 87 in Shanghai and none in Beijing. The sample cannot represent the whole market. Keep subsequent delistings in historical lists and verify code changes and reporting obligations. A year-end listing screen only identifies gaps.

## Match by announcement

Build from the repository root with Java 21 and Maven. [Verify the underlying files](java-audit.md) first. This command reads inventories offline. Keep inputs and outputs in a separate local research directory.

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar cn-gaps "$REGISTRY" "$PLAN"
```

REGISTRY is the verified inventory. PLAN is UTF-8 CSV with the exact header `code,year,id` for six-digit code, fiscal year and announcement ID. Keep leading zeros. Include only screened original candidates. Duplicate IDs and identity conflicts fail the whole run. Output sorts by descending consecutive prior years with filings, counting each fiscal year once. The same announcement is held. Another filing for that code and year is other_version. The status missing means the code and fiscal year have no filing in the registry. The list grants no download rights and cannot establish historical availability.

- Of 5,096 candidates, 1,457 were already archived and 3,639 remain. Java and an independent set comparison checked every entry. Two of three truncated transfers were later verified. One remains under review. Collection remains paused.
- Another 76 cases remain unresolved. Compare 28 sets of versions, check 24 prefixes and inspect four special titles. Of 20 initial misses, nine had unconventional titles, six only other years and two only summaries. One each had an empty response, an undated title or an old code. None was promoted automatically.
- Across 2,783 early gaps for 658 older codes, checking archived development index pages found 1,881 single conventional titles with no competing candidate, 311 requiring review, 590 without a verified index and one without a candidate. Titles cannot substitute for original documents.
- Screening on observed outcomes in both studies leaves 759 useful records for retrospective verification only. Never select a new study on that basis. A separate inventory groups by exchange with deterministic hash order and ignores future outcomes.

## Adjustment factors without prices

Of 7,863 security-days in 2025, 4,412 fell after delisting, ten on the delisting date and 3,388 matched suspension flags directly. For the other 53, check the [Beijing exchange mapping](https://www.bse.cn/service/code_mapping.html) and [cutover notice](https://www.bse.cn/important_news/200026735.html). None of the four securities joined the [pilot](https://www.bse.cn/important_news/200025487.html). All matched suspension flags using the old code strictly before 9 October 2025.

| Old code | New code | Security-days |
| --- | --- | ---: |
| 835305 | 920305 | 6 |
| 839680 | 920680 | 32 |
| 872808 | 920808 | 10 |
| 831961 | 920961 | 5 |

This reconciles identifiers only. No prices were changed or imputed. Do not infer mappings from suffixes or assume an entire session was untradeable.

## Forecasts and missing exits

Repeat the [ten-year study](decade.md) separately in Shanghai and Shenzhen, rebuilding industry groups and ranks. Mean adjusted correlations of cash quality with next-year profitability were +0.159 and +0.141, positive in all nine windows in each market. Three-year R&D against next-year revenue growth averaged −0.027 and −0.045 over five windows each. Excluding the most recent labeled training year reduced the number of cash forecast comparisons to five. Adding cash quality reduced mean absolute rank error by 0.085 percentage points across those windows. R&D retained one comparison. These checks were retrospective.

```sh
python3 -B -m src.quant_alternative_data decade-sensitivity "$SUMMARY"
```

SUMMARY is the study's summary.json. The command checks the study source fingerprint and prints private JSON. Keep price diagnostics local. Average partial rank correlations across years separately for three and twelve months. ICIR divides the mean by the sample standard deviation across years without annualization. It is undefined with fewer than two years or zero dispersion. For the same available spread years, charge 0, 10, 25 or 50 basis points per side on entry and exit of both legs. The adverse case assigns −100% to missing high-leg exits and +100% to missing low-leg exits. This cannot establish actual recoveries or execution constraints.

A separate text extraction check used fixed hash ordering to select 100 development pairs. Both management discussion and governance headings were located in both years for 93 pairs. Seven remain missing. This tests boundaries only. Independent page review and historical timing checks are incomplete. No text factor returns are reported.
