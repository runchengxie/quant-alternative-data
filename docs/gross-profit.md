# Which gross profits carry over?

[中文](gross-profit.zh-CN.md) · [Try the two forecasts](gross-profit.html#en) · [Check the three-report example](business-mix.html#en)

Keeping gross profit from other operations gave a slightly better forecast of total gross profit per 100 yuan of assets. Across 212 A-share companies, the mean absolute error fell from 2.0370 to 1.9474 yuan. That advantage did little to change the ranking of companies within an industry. We saw only one transition, from FY2024 to FY2025.

## How often did each forecast win?

The table uses the evaluation group. The last two rows change the question. A positive difference means the main business alone came closer. The other columns show absolute errors in percentage points and counts of firms where each forecast was closer. We round after subtracting the errors.

| Comparison | Firms | All operations | Main only | Difference | All won | Main won |
|---|---:|---:|---:|---:|---:|---:|
| Next total gross profit to assets | 212 | 1.9474 | 2.0370 | −0.0896 | 111 | 101 |
| Stronger documentation | 125 | 2.0266 | 2.1232 | −0.0967 | 66 | 59 |
| Unchanged comparative amounts | 204 | 1.9560 | 2.0455 | −0.0895 | 106 | 98 |
| Keep FY2024 assets fixed | 212 | 2.4087 | 2.5569 | −0.1482 | 123 | 89 |
| Predict only the main business | 212 | 2.0826 | 1.9346 | +0.1479 | 94 | 118 |

Other operations made a gross profit at 199 firms and a loss at 13. The paired mean differences were −0.0911 and −0.0664 points respectively. The latter group is too small for a broad conclusion. Dropping any one of 127 industries gave differences from −0.1038 to −0.0648.

**The typical difference was smaller.** The median paired difference was −0.0073 points. After seeing the scores, we [checked the contribution of large differences](../src/quant_alternative_data/evaluation/gross_impact.py) using the same rows. Order the firms by the absolute difference between their two absolute errors. Take the largest tenth, rounding the count up and including boundary ties. These 22 firms accounted for 50.2% of the sum of absolute differences. Restoring the signs, they contributed −0.0706 points and the other 190 contributed −0.0189 to the full mean. Both sums use the original denominator of 212. The large group therefore explains about 79% of the net advantage. No firm was removed.

**Ranking was a different test.** Only 70 companies across 17 industries had enough peers. Changing the forecast left 62 predicted ranks identical. Four firms had smaller rank errors with all operations and four with main only. On the 0–100 rank scale, the errors averaged 11.0884 and 10.8503. The difference was +0.2381 points, or +0.3922 with equal industry weights. A small change in gross profit accuracy is weak evidence for choosing between stocks.

## Who dropped out?

We set aside the one code with multiple versions and allocated the rest before developing the reader. Of 714 evaluation codes, 242 lacked a matched two-year note and income statement, 57 more lacked the required asset readings and one failed the independent confirmation. Another 171 lacked sufficient currency evidence, 18 failed the identity check and 13 failed the listing check. None of the survivors missed the date cutoff. Just 212 of 714 remained, about 30%. The exclusions can change the answer. All 212 matched the external accounts by announcement date, 196 had retrieval evidence for both documents and 134 had matching validated registration numbers. Only 125 met all three checks.

The separate development group retained 72 of 235 firms. Its mean difference was −0.0199 points, with a median of −0.0193. Omitting one industry could reverse that result. We never pool this group with evaluation. [Switch samples](gross-profit.html?sample=development#en) to inspect the reader’s development results.

## Two forecasts for the same company

Assume the business keeps earning as much gross profit per unit of assets next year. Does dropping profit from other activities improve the forecast? We let the accounts answer. “Other” is a label in the revenue note. The [Chinese disclosure guidance on nonrecurring items](https://www.csrc.gov.cn/csrc/c101954/c7451398/content.shtml) calls for examining the nature of the transaction and the company’s business. A label alone cannot tell us whether the profit will recur.

[Sparkline’s July 2025 article on durable advantages](https://www.sparklinecapital.com/post/buffetts-intangible-moats) motivated the question. [Novy-Marx (2010)](https://www.nber.org/papers/w15940) studied gross profit scaled by assets and stock returns. We use the denominator to compare two accounting forecasts of our own design. The test has one annual transition and contains no stock prices.

Let M be main-business revenue less its cost and O be other revenue less its cost. A denotes consolidated closing assets. All three amounts refer to the same financial year. We use operating cost (营业成本) rather than the broader total operating expense line (营业总成本). The numerator can be negative. Neither forecast allocates assets to individual lines.

| Quantity | Calculation in percentage points |
|---|---|
| Carry forward all gross profit | 100 × (M₂₄ + O₂₄) / A₂₄ |
| Carry forward only the main business | 100 × M₂₄ / A₂₄ |
| Primary outcome | 100 × (M₂₅ + O₂₅) / A₂₅ |
| Change the outcome to main business | 100 × M₂₅ / A₂₅ |
| Keep the asset base fixed | 100 × (M₂₅ + O₂₅) / A₂₄ |

For each issuer, subtract the main-only forecast’s absolute error from the all-business forecast’s absolute error. A positive difference favors the main-only forecast. We average those paired differences with one vote per issuer. The median and counts of wins, exact ties and losses use the same pairs. The program uses integer fen and rational ratios. It rounds the displayed results separately. No fitted weights, outlier removal, substitutions or significance test.

The alternative targets test different questions. Using only the main business as the outcome gives an advantage to the forecast defined on that same basis if other profits persist. Fixing the asset base removes one source of movement in the outcome. The later report’s FY2024 comparative only determines membership of the unchanged subset. Both forecasts always come from the original FY2024 report.

## What went into the test

We started with the [same 950 A-share codes](revenue-pairs.md). [Xiong’an New Power](business-mix.md) has two FY2024 versions. All three of its reports stay outside both groups. The archive already required two filings, so it misses companies without the later report. This limits the inference even for the remaining 949 issuers.

On 29 December 2026 at 19:18 UTC, before scanning this panel of notes, we recorded the rule and its [fingerprint](../artifacts/studies/gross-profit.json). Take SHA-256 of the UTF-8 string `qad-profit-v1|` followed by the six digits of the code. First hex digit 0–3 assigns the **company** to development. The rest go to evaluation. We had previously examined revenue in this archive and knew the three-report example. At 20:03 UTC we locked the [reader and scoring code](https://github.com/runchengxie/quant-fundamental-research/commit/3d892b830702b4e24940feba5ed68196bc51885e) before applying it to the evaluation notes. This separates parser development from evaluation on this field. Neither group is a fresh market period. The CN1 blind sample is excluded.

[Java](../src/java/src/main/java/filings/cn/BusinessNote.java) looks for a single consolidated note covering both periods and three printed rows, main business, other business and total. Each row must show revenue and cost for both periods. The four column sums must agree exactly and match the group income statement. Adjacent pages can join at a recognized footer and same-year report heading. Blank amounts and parent-only figures stay out.

[The second reader](../src/quant_alternative_data/evaluation/business_rows.py) uses Apache PDFBox with independently parsed text from the same original pages. We compare the amounts and their printed precision. Positive closing assets must come from the group balance sheet. The closing column can be accompanied by the prior close or a January opening balance. We never substitute one for the other. A shared choice of pages can still leave a common error. The separate [SQL check](../tests/check_gross_profit.py) recomputes the errors and ranks from the saved amounts. Neither check replaces reading the footnotes in context.

We require explicit CNY evidence for the tables or a unique CNY definition in the report glossary. Both reports need the same verified code and full legal name, aligned to the issuer file. We drop conflicting identifiers and require listing by 31 December 2024 with no recorded delisting before the second disclosure or name change between disclosures. Publication days from CNINFO must fall between 1 January and 31 May of the following year, inclusive. These dates cannot prove when a PDF was first accessible or when an investor received it.

For the stricter subset, both reports must have the same validated registration number, evidence of retrieval and an independent match on sales, operating cost and assets. We match full security identifier, period and actual announcement day in the 21 November 2026 snapshot of consolidated statements for general companies. Every value must agree to printed precision and all duplicates must agree to the cent. The external amounts never select a row. These later observations verify consistency only.

For industry ranks we use a single level-three classification effective on 31 May 2025 with an exclusive end date. The history was observed on 8 July 2026. It cannot prove what investors knew in May 2025. In industries with at least three firms, the program separately ranks each forecast and the outcome, assigns average ranks to ties and scales each to 0–100. A rank point is a position within that industry, distinct from a percentage point of assets. We require ten groups and 50 eligible companies to report rank errors. We also give each group equal weight. The leave-one-industry-out range uses the primary level errors, removes one known industry at a time and keeps unclassified firms.

## Reproduce offline

Run the [revenue comparison and page checks](revenue-continuations.md) first. Reuse `JOB`, `SAVED`, `PREVIOUS`, `BOX`, `ARCHIVE`, `JAR`, `RUNTIME` and `PDFBOX`. Build the current audit JAR with Java 21. Use a fresh absolute private path outside Git for `LISTS`. Set `REFERENCE` to the root of the approved observations and `SNAPSHOTS` to the original private JSON inventory of relative Parquet paths, hashes and row counts grouped by `income`, `balancesheet` and `sector`. DuckDB 1.4.3 was used. The repository supplies the [hashes](../artifacts/studies/gross-profit.json), [code](../src/quant_alternative_data/evaluation/gross_profit.py) and [aggregate output](gross-results.mjs). Full reproduction requires the archived inputs and access to those observations.

```sh
set -eC
umask 077
python -B -m src.quant_alternative_data business-manifests "$JOB" "$LISTS"
for part in development evaluation; do
  scan="$LISTS/$part"
  mkdir "$scan" "$scan/pages"
  java -Xmx620m -jar "$JAR" cn-statements "$LISTS/$part-saved.csv" "$SAVED" \
    --business-note > "$scan/note-saved.csv"
  if [ -f "$LISTS/$part-fresh.csv" ]; then
    java -Xmx620m -jar "$JAR" cn-statements "$LISTS/$part-fresh.csv" "$JOB/fresh/layout" \
      --business-note > "$scan/note-fresh.csv"
  fi
  for kind in notes costs assets; do
    python -B -m src.quant_alternative_data business-pages "$ARCHIVE" "$JOB" "$scan" \
      "$scan/pages/$kind" "$RUNTIME" "$PDFBOX" --part "$part" --kind "$kind"
  done
  python -B -m src.quant_alternative_data gross-profit "$JOB" "$PREVIOUS" "$scan" \
    "$scan/pages" "$BOX" "$REFERENCE" "$SNAPSHOTS" "$scan/check" --part "$part" > "$scan/counts.mjs"
  python -B -m tests.check_gross_profit "$scan/check"
  python -B -m src.quant_alternative_data gross-impact "$scan/check/pairs.json" --part "$part" > "$scan/impact.mjs"
  python -B -m tests.check_gross_impact "$scan/check" "$part"
done
cat "$LISTS/development/counts.mjs" "$LISTS/evaluation/counts.mjs" | cmp - docs/gross-results.mjs
cat "$LISTS/development/impact.mjs" "$LISTS/evaluation/impact.mjs" | cmp - docs/gross-impact.mjs
```

Each PDFBox folder supports its own `STOP` and `--resume` as in the earlier study. Resume only that incomplete command with unchanged inputs. A new run cannot overwrite the existing files. The [revenue reading manifest](../artifacts/studies/revenue-continuations.json) now includes the missing hash for `complete.json`. Replaying all 1,764 windows reproduced the published [revenue counts](revenue-continuations.mjs) byte for byte.

Without the private files, run the [Java exercise](java-audit.md), `python -B -m unittest tests.test_business_manifest tests.test_business_pages tests.test_business_rows tests.test_business_reference tests.test_gross_signal tests.test_gross_profit tests.test_gross_impact` and `node tests/gross-profit.test.mjs`. The fixtures use synthetic amounts.
