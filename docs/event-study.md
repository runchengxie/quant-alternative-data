# R3 event availability audit

[简体中文](event-study.zh-CN.md) · [Backlog](todo.md)

Use [Research Desk’s complete export](https://github.com/runchengxie/research-desk/blob/main/docs/company-events.md) from a store approved for this study. Keep inputs and results private. Set RUN to a new directory outside Git, STORE to the ledger and RESEARCH_DESK_CHECKOUT to the trusted checkout with Node 24.22.2+ and dependencies installed. From this repository run the following commands with a calendar saved in RUN.

```sh
script="$RESEARCH_DESK_CHECKOUT/packages/editorial-workbench/scripts/company-events.ts"
(umask 077 && set -C && node "$script" --store "$STORE" --export-history > "$RUN/history.json")
python3 -B -m src.quant_alternative_data event-study "$RUN/history.json" "$RUN/calendar.json" --as-of 2026-02-03T01:30:01Z
```

The synthetic calendar `{"market":"SSE","expected":["demo-01"],"calendar_start":"2026-02-01T00:00:00Z","opens":["2026-02-03T09:30:00+08:00"]}` yields one sample with the ledger example. Set expected IDs independently. Supply a complete, licensed exchange schedule for the market and interval. The audit cannot distinguish gaps from holidays.

The audit verifies the entire `company-events.history.v1` snapshot before selection, including scope, contiguous versions, row count, last version per ID, digest and timing. The existing optional calendar field `history_sha256` still pins the history alone.

## Freeze membership and trading sessions

Review the IDs, market and full calendar independently before seeing outcomes. Use `--freeze` to keep the manifest in a separately controlled private directory, REVIEW. These examples refuse to overwrite existing files. If generation fails, inspect the inputs and discard any empty output.

```sh
(umask 077 && set -C && python3 -B -m src.quant_alternative_data event-study \
  "$RUN/history.json" "$RUN/calendar.json" --freeze > "$REVIEW/claims.lock.json")
python3 -B -m src.quant_alternative_data event-study "$RUN/history.json" "$RUN/calendar.json" \
  --lock "$REVIEW/claims.lock.json" --as-of 2026-02-03T01:30:01Z
```

`replay-inputs.v1` records the market, calendar start and counts, with separate digests for the expected ID set, ordered opens and full history. ID order and equivalent zone offsets do not matter. Use offset timestamps with up to six fractional digits for the calendar and milliseconds for ledger entries. A different market, an omitted future open, an equal-size ID substitution or an alternative history fails verification. Each query records its own cutoff so one lock can serve multiple replays.

Reports include `input_lock` and `lock_verified`. Only an exact match against the supplied lock sets the flag. Exploratory coverage remains available without one. Preserve old files and document a new freeze when inputs change. A lock detects drift. It cannot establish when it was created, whether the original calendar was complete or whether every correction was recorded. Check receipts, models and outcomes separately.

Even an unfiltered `--history` query lacks this manifest. For a prior `company-events.result.v1` file with no cutoff, use `--legacy-history` only for inspection. The output is `event-study.legacy.v1` with `legacy_samples` and no verified digest. It cannot be scored or used with a pinned panel. Regenerate the export from the approved ledger for research.

The event-study.v1 report uses the latest of publication, observation and effective times and the first strictly later open. Multiple corrections before that open collapse to the last available version. Coverage is the fraction of expected IDs with at least one aligned sample. Report missing IDs, missing times, revisions, publication proxies and out-of-calendar cases separately. Inspect delay_seconds and disputed before analysis. Date-end proxies never qualify. Retain prior exports to audit deletions.

After reviewing coverage, add `--forecasts predictions.json` to the command with `--lock`. Scoring requires a matching lock. Supply a JSON array with id, version, sha256, trained, forecast, outcome (three offset timestamps), actual, baseline and augmented (finite numbers). Forecast after training and observation, before the open, with outcomes after the open. Positive MAE reduction means smaller absolute errors on the supplied pairs. Synthetic checks establish no investment result, industry coverage or ten-year history.

Collection remains separate. [SEC access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) requires identification and aggregate rate control. The existing per-client one-second spacing cannot coordinate machines. The [CNINFO](https://www.cninfo.com.cn/) index reader stops on refusals and Retry-After. No general harvesting or redistribution license was confirmed. Use authorized saved data only.

## Check both directions offline

Run `RESEARCH_DESK_CHECKOUT="$RESEARCH_DESK_CHECKOUT" python3 -B -m unittest tests.desk_handoff` from this repository. All three tests use temporary stores. One synthetic case admits two of five IDs, including the disputed second version. Another sends a [reviewed catalog](filings.md) back to the workbench. Either security finds the same filing once. Missing publication time excludes it at a cutoff.

The third test imports [48 summaries of 40 annual reports](annual-evidence.md) twice, checks the private and research history digests and verifies two independent issuer rosters. All 48 lack observation times. Both synthetic calendars yield zero samples.

## What was available at the first open?

None of 20 earnings releases was usable from this archive at its first post-release open. The [reviewed list](../artifacts/us1/announcements.csv) covers two releases per company for ten US semiconductor companies, April–September 2026. It was assembled in December. This retrospective check measures the local archive. It cannot establish industry-wide coverage, historical investability or when an outside reader saw a release.

| Evidence in the index | Releases |
| --- | ---: |
| Stated publication time, verified original and receipt | 6 |
| Publication time only | 4 |
| Verified original and receipt without a confirmed publication time | 4 |
| Neither time | 6 |

Ten original HTML files matched their URL, SHA-256 and receipt time. For the six with both times we also checked each displayed timestamp against the index. A page date, an unconfirmed machine timestamp and a separate SEC exhibit cannot fill a missing release time. The six receipts arrived on 24 December, after the regular open. Median delay was 4,616.52 hours, spanning a median of 134 missed opens (range 98–170).

At 1 October 2026 00:00 New York time, none had both timestamps available. By 27 December 2026 14:46:20 UTC, 6/20 were ready, with **0/20 elapsed eligible opens**. The next scheduled regular open was 28 December at 14:30 UTC. Treat it as pending. No execution, forecasts or returns were tested.

A separate [Research Desk](https://github.com/runchengxie/research-desk/commit/8f60558d5dfe14b0747d01c12eb6c263508fdf5a) import used the ten reviewed titles, with effective times on 27 December. Original receipt times were rounded up to milliseconds for E1. A second import added nothing. The export had ten missing IDs, four incomplete times, six pending opens and no revisions. There was one archived version per title. Earlier edits cannot be ruled out. The five Blackwell summaries are a separate replay check. None of these earnings headlines establishes product delivery.

### Reproduce the receipt check

Use an empty external task directory in RUN and the authorized flat HTML directory in IR_ARCHIVE. Each example.html.meta contains the original url, first_seen and sha256 for example.html. Missing files stay in the denominator. A changed file, mismatched receipt or symbolic link fails the check. Only versions identified by the reviewed index can count. No live provider or model is used.

Use the [Nasdaq US schedule](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule) reviewed on 27 December 2026. This example covers 2026 regular opens. Early closes do not change the opening time. Check the schedule again for other windows. The command checks ordering and local hours but cannot detect a missing session or stock-specific halt.

```sh
python3 -B - "$RUN/calendar.json" <<'PY'
import csv, json, sys
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

closed = {"01-01", "01-19", "02-16", "04-03", "05-25",
          "06-19", "07-03", "09-07", "11-26", "12-25"}
ny = ZoneInfo("America/New_York")
days = (date(2026, 1, 1) + timedelta(days=i) for i in range(365))
opens = [datetime.combine(d, time(9, 30), ny).isoformat() for d in days
         if d.weekday() < 5 and d.strftime("%m-%d") not in closed]
with open("artifacts/us1/announcements.csv", encoding="utf-8") as f:
    ids = ["ir." + r["ticker"] + "." + r["fiscal_label"].replace(" ", "")
           for r in csv.DictReader(f)]
assert len(opens) == 251 and len(set(ids)) == len(ids) == 20
with open(sys.argv[1], "x", encoding="utf-8") as f:
    json.dump(dict(market="NASDAQ", calendar_start="2026-01-01T00:00:00-05:00",
                   expected=ids, opens=opens), f)
PY
(umask 077 && set -C && python3 -B -m src.quant_alternative_data release-coverage "$RUN/calendar.json" \
  --archive "$IR_ARCHIVE" --as-of 2026-12-27T14:46:20Z --freeze > "$REVIEW/releases.lock.json")
python3 -B -m src.quant_alternative_data release-coverage "$RUN/calendar.json" \
  --archive "$IR_ARCHIVE" --as-of 2026-12-27T14:46:20Z --lock "$REVIEW/releases.lock.json"
python3 -B -m src.quant_alternative_data announcements --delays --as-of 2026-12-27T14:46:20Z
```

Use a separate release lock. It binds the full reviewed index and the set of verified originals by ID. Losing an original changes that set. Preserve the original archive to reproduce a past run. Release and claim locks are not interchangeable.

At the 28 December 2026 07:03 UTC cutoff, we replayed the same 20 entries, 251 opens and complete Desk export. All previous report fields matched in both commands with and without verification. Ten originals were verified and all six complete records were pending an open. Both commands rejected the prior lock after removing either the 23 or 28 December session in memory. These earnings records cannot establish product delivery.

Repeat with `--as-of 2026-10-01T00:00:00-04:00`. The counts of missing fields and verified originals describe the full archive. Only rows observed before the cutoff contribute to ready. opened requires a strictly later open before the cutoff. timely counts the subset usable on the first open after publication. The older announcements command checks index fields alone.

For E1 use `event-study history.json calendar.json --as-of 2026-12-27T14:46:20Z`. The cutoff is exclusive for observations, sessions and forecast outcomes. Without a cutoff the supplied schedule may include future opens. pending_open, after_cutoff and superseded are diagnostics. When a dated correction with only day-end precision supersedes a version before the same open, neither enters the sample. Only samples should reach downstream analysis. Keep complete histories, receipts and per-record results outside Git.

## Source permissions checked on 27 December 2026

Keep investor-relations collection off. We checked the five hosts behind the ten existing originals, with one request per robots file and no retrieval of news pages. Entries below refer to the generic user-agent group. The check used the existing owner archive. Receipt verification establishes neither permission nor a right to retain or redistribute files. Confirm site scope, individual releases and any separate license before reuse.

| Host and policy | Practical limit |
| --- | --- |
| [AMD](https://www.amd.com/en/legal/copyright.html) · [robots](https://ir.amd.com/robots.txt) | The response was HTML-labelled and listed /form-submit. The site limits use and restricts commercial and public reproduction. |
| [Intel](https://www.intel.com/content/www/us/en/legal/terms-of-use.html) · [robots](https://www.intc.com/robots.txt) | Empty HTTP 200. Section 4.1.14 restricts automated searches without written permission, with a narrow exception. Confirm applicability to the investor host. |
| [Microchip](https://www.microchip.com/en-us/about/legal-information/website-terms-and-conditions) · [robots](https://ir.microchip.com/robots.txt) | The HTML-labelled response listed /form-submit. Its content license excludes robots, mining and similar extraction. |
| [NVIDIA](https://www.nvidia.com/en-us/about-nvidia/terms-of-service/) · [robots](https://nvidianews.nvidia.com/robots.txt) | The file excludes /file. Section 3.2 also restricts automated access and extraction. |
| [Micron](https://www.micron.com/legal/terms-of-use) · [robots](https://investors.micron.com/robots.txt) | The file specifies a 10-second delay. The terms constrain automated request volume and limit ordinary personal viewing to transient storage. Obtain separate confirmation for an archive. |

Recheck the exact host and redirects before any separately authorized access. Stop on refusals, challenges or unclear rights. Do not treat a time delay as permission. This review covers no other hosts.
