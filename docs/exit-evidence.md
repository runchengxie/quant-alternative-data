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

We linked [public documents for all 61 companies](../artifacts/studies/delisting-terms.csv). Search by name or either code in the [directory](exits.html?notice=600747#en). Each category describes the main evidence we selected. A company can have other arrangements.

| Evidence | Companies | What we could establish |
|---|---:|---|
| Share exchange | 5 | Stated ratio and successor. All five successors had a quote at the scheduled exit. Rounding, eligibility and delivery still matter. |
| Cash election | 1 | An eligible holder [could elect CNY 6.42](https://static.cninfo.com.cn/finalpage/2024-09-06/1221146786.PDF#page=2). The [total paid](https://static.cninfo.com.cn/finalpage/2024-09-13/1221217961.PDF#page=1) does not identify individual elections. |
| Share registration | 49 | A notice describes the registration procedure. For [Shen Tiandi](https://www.tfzq.com/8960378932557775107.html), a [later filing](https://static.cninfo.com.cn/finalpage/2025-06-04/1223762854.PDF#page=1) supplies the board code. |
| Transfer schedule | 6 | The notices for [Dalian Dafu](https://pdf.dfcfw.com/pdf/H2_AN202006161385360414_1.pdf#page=1) and [Songdu](https://pdf.dfcfw.com/pdf/H2_AN202309111598202041_1.pdf#page=1) give specific start dates. Four further schedules appear below. We did not treat a projected deadline as a start date. |

The corrected Dalian Dafu schedule gives June 19, 2020, 18 calendar days after the June 1 observation. Even a valid later quote cannot fill that gap. For Huaye, the [delisting announcement](https://static.cninfo.com.cn/finalpage/2020-01-31/1207285956.PDF#page=1) gives February 5, 2020. The [registration notice](https://finance.sina.com.cn/roll/2020-02-21/doc-iimxyqvz4579927.shtml) gives February 6. Both dates fall inside the same holding window. Keep the instrument date and record the conflict. Stop if either date falls outside the window.

The public register links issuer and broker disclosures, including copies on financial sites. Names are search labels. Match on original exchange code and delisting date. The transfer board code is separate from a successor received in a merger. The source date follows the publication or archive page of the main document, including the archive date for PDFs. Dates use China Standard Time (UTC+8). An archive date cannot establish first public availability. Context documents can be later still.

On December 26, 2026, Java read the original 18,326 assignments and Python used the 176 distinct gaps. Both found seven main sources dated after the scheduled exit, one date disagreement and one of the two announced starts after that exit. Earlier document dates alone cannot establish what an investor knew. The analysis is retrospective. The original 176 classifications and follow-up dates are unchanged. No individual settlement, realized proceeds or new return is inferred.

### Four original transfer notices, checked on 28 December 2026 UTC

The [NEEQ register](https://www.neeq.com.cn/disclosure/snadc_announcement.html) provides the initial schedules. Search by transfer code and notice date. Each linked first page names the former exchange code and the new board code. The last column retains the later source used in the first review. The dates describe an announced opportunity, without proof of a trade or the proceeds of an individual holder.

| Company and board code | Notice | Scheduled start | Auctions per week at launch | Earlier research source |
|---|---|---|---:|---|
| [Gangtai · 400097](exits.html?notice=600687#en) | [26 Aug 2021](https://www.neeq.com.cn/uploads/1/file/public/202108/20210826170734_op1r01wkah.pdf#page=1) | 30 Aug 2021 | 3 | [Filing](https://pdf.dfcfw.com/pdf/H2_AN202511121780004415_1.pdf#page=1) |
| [Yihua · 400099](exits.html?notice=600978#en) | [6 Dec 2021](https://www.neeq.com.cn/uploads/1/file/public/202112/20211206154058_hd50wfpex0.pdf#page=1) | 8 Dec 2021 | 3 | [Report, p. 5](https://static.sse.com.cn/disclosure/bond/announcement/company/c/new/2026-08-27/122405_20260827_CU4C.pdf#page=5) |
| [Zhongchang · 400172](exits.html?notice=600242#en) | [16 Aug 2023](https://www.neeq.com.cn/disclosure/2023/2023-08-16/1692171324_568770.pdf#page=1) | 18 Aug 2023 | 3 | [Filing](https://pdf.dfcfw.com/pdf/H2_AN202605251822853664_1.pdf#page=1) |
| [Yuetai · 400191](exits.html?notice=600393#en) | [6 Sep 2023](https://www.neeq.com.cn/disclosure/2023/2023-09-06/1693985593_619064.pdf#page=1) | 8 Sep 2023 | 5 | [Court notice](https://pccz.court.gov.cn/pcajxxw/pcgg/ggxq?id=DEA1160FF1C13009AE61FC7CC13A435D) |

Gangtai and Yihua were scheduled to start 90 and 190 calendar days after 1 June 2021. Yihua’s later report lists 18 December for board entry. Its [22 December notice](https://www.neeq.com.cn/disclosure/2021/2021-12-22/1640160938_287499.pdf#page=1) records trading on 17 December. We use the original 8 December schedule and leave the first actual trade unverified. Zhongchang and Yuetai both had scheduled starts before 3 June 2024. Zhongchang [cut its frequency](https://www.neeq.com.cn/disclosure/2023/2023-08-31/1693470769_511418.pdf#page=1) from three auctions to one per week effective 4 September 2023. The initial schedule alone cannot establish liquidity at the exit.

On the same 18,326 assignments and 176 distinct gaps, independent Java and Python date checks now agree on six primary documents after the scheduled exit, three of six scheduled starts after that date and one delisting-date conflict. All 61 securities still have supporting records. No price, classification of the gap or return changed.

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
evidence notices > "$RUN/notices.mjs"
cmp docs/exit-notices.mjs "$RUN/notices.mjs"
java -Xmx240m -jar src/java/target/filing-audit.jar cn-notices \
  "$RUN/private/positions.csv" artifacts/studies/delisting-terms.csv > "$RUN/timing.json"
python -B - "$RUN" <<'PY'
import json, sys
from pathlib import Path
run = Path(sys.argv[1])
java = json.loads((run / "timing.json").read_bytes())
python = json.loads((run / "events/summary.json").read_bytes())["notice_timing"]
if java != python:
    raise SystemExit("Date counts differ")
print(java)
PY
~~~

The replay checked 77 original input fingerprints and preserved the fixed CN1 exclusions. Each study group is frozen before checking outcomes. The Java [exit window](../src/java/src/main/java/filings/exits/ExitWindow.java) is checked independently by [Python](../src/quant_alternative_data/evaluation/exit_check.py). Retain the private receipts and output files only in the task directory. The chart command exports dates and counts only. The aggregate is descriptive and was reconstructed later.

`notices` reads only the fixed [public register](../artifacts/studies/delisting-terms.csv), independently of the private assignments. `cn-notices` emits audit counts only.
