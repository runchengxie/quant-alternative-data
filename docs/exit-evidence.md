# Where did the 12-month prices go?

[简体中文](exit-evidence.zh-CN.md) · [Original design](decade.md)

## Rules set on 26 December 2026

We already know the original spreads and missing counts. This diagnostic asks which original assignments lack evidence at the fixed exit date. It does not introduce a new return hypothesis.

- Replay the existing A-share cash and R&D screens at revision 72e05a6 with their original controls. Freeze the upper and lower fifths before inspecting any outcomes. Retain the original equal leg sizes, ticker tie-breaks and entry eligibility. Skip only years without an elapsed 12-month window or a formed group.
- Recheck the exact first June sessions and original inputs. Require a positive close, positive volume and a positive same-day adjustment factor. Distinguish absent daily rows, unusable volume, unusable close and unusable factor in that order. No carry-forward.
- At the scheduled date, flag an upper limit on a low-group cover and a lower limit on a high-group sale. Distinguish a close at that limit from a full-day single-price bar there. Track missing or unusable limits separately. A daily bar cannot prove whether any order was executable.
- For a missing original value only, find the first later qualifying close within 20 subsequent SSE sessions. Count cumulative coverage by sessions 1, 5 and 20. Never use a new listing to recover a price. Use current listing and delisting metadata only to label gaps and prevent a new security from entering the diagnostic. Do not infer a suspension, cancellation price, distribution or total loss.
- Keep every original outcome unchanged. Privately repeat the existing adverse assumption (−100% for an unresolved upper-group outcome and +100% for a lower-group outcome, 25 bp per side on both legs) after allowing delayed observations separately at each horizon. These are artificial stresses with different holding periods. They do not bound the losses or estimate delisting proceeds. No trading simulation or signal release.

## What the records show

[Explore the dates](exits.html#en). Java and Python agreed on all 18,326 assignments. The cash and R&D studies overlap. Their 205 gaps include 29 shared events. Deduplicating all assignments by security code and scheduled date gives 15,657 observations and 176 gaps across 173 securities. Every gap lacks the daily row. None is explained solely by a missing adjustment factor.

| Original assignments | Total | Missing upper / lower | Already delisted | Quote within 20 sessions |
|---|---:|---:|---:|---:|
| Cash | 11,812 | 92 / 60 | 51 | 54 |
| R&D | 6,514 | 27 / 26 | 28 | 18 |
| Unique security and date | 15,657 | 176 total | 61 | 63 |

In the cash study, 41 of the 92 missing upper-group observations had already delisted, versus ten of 60 in the lower group. Dropping both sets need not cancel out. Among cash observations with prices, 18 had a single price at the adverse limit and 142 others closed at that limit. Two had insufficient limit evidence. The corresponding R&D counts were nine, 75 and zero. These flags do not reveal order queue priority or available size.

### Evidence for the gaps

We reconciled the retained [listing dates](https://tushare.pro/document/2?doc_id=25), [daily suspension records](https://tushare.pro/document/2?doc_id=214) and [price limits](https://tushare.pro/document/2?doc_id=183). The suspension receipt covers 507,827 rows from a request spanning January 2008 to September 17, 2026. Only an unambiguous S record with no intraday interval qualifies. A missing record cannot establish that trading was open.

- 61 issuers had delisted by the scheduled date. Another 112 cases have a matching full-day trading suspension. This includes all 51 gaps on June 1, 2018.
- Three other cases on June 3, 2019 were under listing suspension. See [Jinya, effective May 13](https://www.szse.cn/certificate/secondb/GEMdynamice/t20190510_567085.html), [Longlive, May 15](https://disc.static.szse.cn/download/disc/disk01/finalpage/2019-05-11/c297053e-b3c9-4873-84e5-e774c058009b.PDF#page=1) and [Protruly, May 24](https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20190517_72734475.shtml). The [review list](../artifacts/studies/listing-suspensions.csv) only applies on those checked dates.

Cumulative reappearances were 11, 37 and 63 at 1, 5 and 20 sessions. After inspecting those gaps we added a coverage-only search through 60, 120 and 252 sessions. Counts reached 88, 102 and 106. Stop at the first valid observation, delisting or December 2, 2026, whichever comes first. Eight more stocks delisted before a new quote. One remained missing at 252 sessions. A separate review found [Jinya trading again on June 18, 2020](https://static.cninfo.com.cn/finalpage/2020-06-18/1207939820.PDF#page=1), session 255. We did not extend the sample to count it.

### What delisting means for investors

We reviewed [nine cases](../artifacts/studies/delisting-terms.csv) among the 61. Five had share exchanges. Their successors all had quotes on the original target date. This alone cannot establish individual entitlements, rounding, timing, corporate actions or realizable prices. The [Yaxing election](https://static.cninfo.com.cn/finalpage/2024-09-06/1221146786.PDF#page=2) required an eligible submission. The [aggregate payment notice](https://static.cninfo.com.cn/finalpage/2024-09-13/1221217961.PDF#page=1) cannot tell us who opted in. Three other cases have registration or transfer notices. No individual proceeds are verified. Terms for another 52 cases remain open.

## Reproduce offline

Use the original private study directory as `DECADE`, the same platform manifest as `CONTRACT`, and an empty private directory outside Git as `RUN`. Supply the verified `suspend_d.parquet` file as `SUSPEND` with its adjacent `suspend_d.receipt.json`. We used Python 3.13 with DuckDB 1.4.3 and Java 21. The platform checkout was e952518. The historical provider snapshot is independent of the checkout. Its instruments are dated December 2, daily prices, adjustments and limits December 18, 2026. Keep all available versions and hashes.

~~~sh
set -eu
umask 077
set -C
mvn -B -ntp -f src/java/pom.xml clean verify
evidence() { python -B -m src.quant_alternative_data exit-evidence "$@"; }
evidence stage "$CONTRACT" "$DECADE" "$RUN/private"
java -Xmx320m -jar src/java/target/filing-audit.jar cn-exits "$RUN/private" > "$RUN/audit.csv"
evidence check "$RUN/private" "$RUN/audit.csv" > "$RUN/diagnostics.json"
evidence trace "$RUN/private" "$RUN/audit.csv" "$CONTRACT" "$SUSPEND" "$RUN/events"
evidence chart "$RUN/events/summary.json" > "$RUN/counts.mjs"
cmp docs/exit-counts.mjs "$RUN/counts.mjs"
~~~

The replay checked 77 original input fingerprints and preserved the fixed CN1 exclusions. Each study group is frozen before checking outcomes. The Java [exit window](../src/java/src/main/java/filings/exits/ExitWindow.java) is checked independently by [Python](../src/quant_alternative_data/evaluation/exit_check.py). Retain the private receipts and output files only in the task directory. The chart command exports dates and counts only. The aggregate is descriptive and was reconstructed later.
