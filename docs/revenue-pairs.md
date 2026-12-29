# Did the next annual report change last year’s revenue?

[简体中文](revenue-pairs.zh-CN.md) · [Replay the disclosures](reading.html?compare=000789#en) · [File coverage](research-panel.md)

[Later checks](revenue-periods.md) raised the count to 885 readable pairs with 37 differences. The original comparison below stays fixed.

We could read both revenue columns in both reports for 779 of 950 A-share codes. In 31 pairs, the number shown for FY2024 changed. Twelve differences survived stricter checks on 263 pairs. The comparison asks how accounting figures change with the publication date. It does not measure investment returns or estimate how often the whole market revises its accounts.

## A margin that rose without an extra yuan of gross profit

The two columns below cover the same fiscal year at Jiangxi Wannianqing Cement. Operating cost here means the line directly below total operating cost in each consolidated income statement. All amounts are CNY.

| FY2024 | [Original, p. 83](https://static.cninfo.com.cn/finalpage/2025-04-23/1223212912.PDF#page=83) | [Next report, p. 82](https://static.cninfo.com.cn/finalpage/2026-03-27/1225035202.PDF#page=82) |
|---|---:|---:|
| Operating revenue | 5,956,579,928.44 | 5,921,058,072.33 |
| Operating cost | 4,924,098,220.17 | 4,888,576,364.06 |
| Gross profit, calculated | 1,032,481,708.27 | 1,032,481,708.27 |
| Gross margin, calculated | 17.3335% | 17.4375% |

Revenue and cost both fell by 35,521,856.11. Gross profit stayed constant. With a smaller denominator, gross margin rose by 0.104 percentage points. We chose a 17.40% cutoff after seeing this example. A screen using the later figure would include the stock. A screen run in 2025 using the original would exclude it. The slider compares the unrounded amounts.

The [23 January 2026 regulatory decision](https://www.csrc.gov.cn/jiangxi/c104168/c7610814/content.shtml) and [24 January notice](https://static.cninfo.com.cn/finalpage/2026-01-24/1224947426.PDF#page=1) describe trades that required net reporting. On 12 February, [the company said it had adjusted some 2024 coal trades](https://static.cninfo.com.cn/finalpage/2026-02-12/1224977043.PDF#page=2) (pp. 2–3). That report does not itemize the entire difference. Within this sequence we can read the new amount on 27 March. We have not established the earliest available timestamp across all sources.

On [page 7 of the FY2025 report](https://static.cninfo.com.cn/finalpage/2026-03-27/1225035202.PDF#page=7) the company checked “No” on retrospective adjustments. We checked the rendered page and both income statements. A change in the comparison column alone cannot establish an error or its cause.

## What survives each check?

We froze the check on 29 December 2026 UTC before comparing values. The [12,642 PDFs](research-panel.md) exclude the reserved cases. Among 950 codes with both fiscal years, one had two FY2024 versions. We set aside all three files for that code. Of the other 949 pairs, 170 lacked at least one jointly verified reading.

| Additional requirement | Pairs left | Same FY2024 amount | Different |
|---|---:|---:|---:|
| Java and Python agree on each report | 779 | 748 | 31 |
| Both reports identify CNY | 481 | 465 | 16 |
| Same full name and corporate ID, name matches listing record | 284 | 270 | 14 |
| Listed across the window, no recorded security name change between filings | 265 | 251 | 14 |
| Dated external records match both original columns and the later comparative | 263 | 251 | 12 |
| Separate download receipts for both copies | 251 | 240 | 11 |

Each row starts from the previous one. The first row compares printed numbers after scaling. A currency mark in the statement or a definition of yuan as CNY in the opening glossary is required for the second row. The identity check looks in the first 25 pages, requires a consistent registered name, the same validated 18-character corporate identifier starting with 91, a matching name in the security master and no contradictory ticker. This conservative screen can miss genuine matches. It cannot rule out a change to the consolidated group. Historical listing records and the name history are retrospective checks.

The adjustment question covers more than revenue. Of the 31 differences, 30 had a “Yes” and one a “No”. Of the 748 equal amounts, 16 had a “Yes”, 637 a “No” and 95 no clear answer. We retain the original and comparative separately even on exact ties. No pair required a rounding allowance. Our rule rounds only the more precise amount to the other printed step, half up.

For the 1,898 files, 1,799 have a retrieval time, 59 have only another first-seen record and 40 have neither. We never substitute processing time. The structured snapshot dated 21 November 2026 supplies original consolidated records and separate comparatives. Match each to its own actual announcement day and printed precision. Conflicting original amounts block a match even when one agrees. Four of the 779 pairs had such a conflict and two had survived the preceding screens. All observations were obtained after the disclosures. These dates cannot establish a live trading window.

## Checking the readers

[Java](../src/java/src/main/java/filings/cn/RevenueColumns.java) checks the labelled columns on a single consolidated income statement page. [Python](../src/quant_alternative_data/evaluation/revenue_rows.py) locates the lines independently in the same saved layout. We require exact agreement on the title, year labels, physical page and row, scale, currency evidence, both amounts and their printed steps. The reader excludes total revenue, parent rows, four-column layouts, explicit adjusted headers, missing prior amounts and split pages. A block means the rule could not establish comparability.

First pass, 1,658 files agreed. Four were Java-only, six Python-only and 230 yielded no candidate in either reader. Recognizing the printed note prefix `注释` in Python resolved the four Java-only cases. That added two equal pairs. All 31 differences were already present. Six Python-only results stay out. The original Java output for seven line items matched the earlier run byte for byte.

We ranked codes separately within each outcome by SHA-256 of `qad-cn-202412-replay-v1|` followed by the six-digit code and checked the first eight or all if fewer. On the original PDFs, a second Poppler pass using word coordinates reproduced both cells on all 32 pages from eight equal and eight differing pairs. Of eight unreadable pairs, five separated the title and figures across pages. Joining the pages for inspection gave four ties and one difference. These five stay out. The other three involved a total with no separate revenue line, four columns or relative year headings. The one multi-version code stayed blocked. This was an automated cross-check with selected page reviews. It shares a PDF engine and supplies no population accuracy estimate.

## What happens when we join a table across a page break?

The [second reading](revenue-continuations.md) uses an independent PDF engine on the same files. [Add the recovered pairs or limit references by date](reading.html?compare=000789&pages=joined#en). The original 779 pairs and the adjustment counts above stay fixed.

## Reproduce on the private archive

Use the built [Java 21 tool](java-audit.md). Set `JOB` to the frozen private study directory, `SAVED` to the existing verified layout directory and `COLUMNS` and `NEW` to unused directories outside Git. The [input digests](../artifacts/studies/revenue-pairs.json) cover the selected inventory, layout receipts, capture evidence, listings, name history, reference records and both Java results. Two Java manifests separate 1,897 retained layouts from one freshly extracted layout. They use the [same receipt format](statement-recovery.md). Install [python-stdnum 2.2](https://pypi.org/project/python-stdnum/2.2/) in the isolated environment or prime the offline cache.

```sh
set -eC
umask 077
mkdir "$COLUMNS"
java -Xmx620m -jar "$JAR" cn-statements "$JOB/saved.csv" "$SAVED" \
  --revenue-columns > "$COLUMNS/columns-saved.csv"
java -Xmx620m -jar "$JAR" cn-statements "$JOB/fresh.csv" "$JOB/fresh/layout" \
  --revenue-columns > "$COLUMNS/columns-fresh.csv"
uv run --offline --no-project --with python-stdnum==2.2 python -B -m src.quant_alternative_data \
  revenue-pairs "$JOB" "$SAVED" "$COLUMNS" "$NEW" > "$COLUMNS/counts.mjs"
cmp "$COLUMNS/counts.mjs" docs/revenue-pairs.mjs
```

The [comparison](../src/quant_alternative_data/evaluation/revenue_pairs.py) writes the private review, sample and counters under `NEW`. Only the [fixed aggregate counts](revenue-pairs.mjs) go to the site. Public tests use synthetic inputs. Without the private records, run `python -B -m unittest tests.test_revenue_pairs`, `mvn -B -ntp -f src/java/pom.xml -Dtest=RevenueColumnsTest,StatementAuditTest test` and `node tests/comparatives.test.mjs`.
