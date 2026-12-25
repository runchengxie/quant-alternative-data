# Market-only baselines for X1

[简体中文](market-baselines.zh-CN.md) · [Backlog M1 and M2](todo.md#x1-cross-market-and-cross-asset-tests)

Do overseas chip stocks or copper spreads improve a forecast that already uses domestic returns? The baseline model computes both signals from what had been received before a stated cutoff. X1 can then test whether company events add anything further.

**All bundled data is synthetic.** Instruments, prices, session hours, holidays and defects are fictional. The M1 link is planted and M2 has none, so the scores only check the code. They say nothing about real markets.

## Run

Python 3.11+, standard library and system timezone data. From the repository root:

[Configure archive paths](local-archive.md)

```sh
root=$(python3 -B -m src.quant_alternative_data archive path) || exit 1
mkdir -p "$root/tasks" || exit 1
run=$(mktemp -d "$root/tasks/market_baselines-XXXXXXXX") || exit 1
python3 -m src.quant_alternative_data synthetic "$run"
python3 -m src.quant_alternative_data baselines "$run"
python3 -m src.quant_alternative_data baselines "$run" --json
python3 -B -m unittest tests.test_market_baselines
```

`synthetic` writes the fixture. `baselines` prints the comparison. `--json` adds each signal with its prices, times, revisions and sources.

## Rules

| Topic | Rule |
|---|---|
| Availability | Use a price only if `available_at` is strictly before the cutoff. Later corrections leave earlier decisions unchanged. |
| Pre-open or intraday | A pre-open cutoff precedes the day's first domestic session. An intraday cutoff falls between the first open and the final close. The two are scored separately. |
| Window | Count sessions that opened after the previous domestic close. The base is the final price of the last session opened by then. A long domestic holiday therefore accumulates several foreign sessions. |
| Finished or open session | A finished session needs its `close`. An open session needs a print no older than `max_age_minutes`. |
| Holidays | A market with no new session gives `no_new_session`, never a zero or repeated return. A date absent from the calendar gives `calendar_gap`. |
| M1 theme | Equal-weighted mean of local-currency returns. A missing, stale or undated member withholds the whole theme. Closed markets drop out and `members_used` shows how many remain. |
| M2 spread | Change in near minus far, divided by the near base price. Night sessions carry the trading date they belong to. |
| Rolls | Both ends always use the pair in force at the latest session. Prices of different contracts are never spliced. An unknown, late or expired mapping withholds the signal. |

Withheld signals keep a reason: `missing`, `stale`, `undated`, `incomparable`, `calendar_gap`, `no_new_session` or a `roll_` status. Contradictory input stops the run.

## Comparison

Both models are least-squares fits on an expanding window, using the same decisions and outcomes.

| Item | Pre-open | Intraday |
|---|---|---|
| Baseline input | Last full domestic day's return | Previous close to the latest price before the cutoff |
| Augmented input | Baseline plus the signal | Baseline plus the signal |
| Outcome | First open to the final close | First print after the cutoff to the final close |

Only outcomes received before a decision can train it. The report gives mean absolute error, root mean squared error, sign hits and a count for every excluded decision.

## Input contract for X1

Version `market-baselines/1`. Supply four UTF-8 CSV files with exactly these columns, plus `config.json`. Timestamps are ISO 8601 with a UTC offset. Calendar and cutoff offsets must match the named market timezone.

| File | Columns |
|---|---|
| `calendar.csv` | `market, timezone, trading_date, segment, status, open_at, close_at, source, source_version` |
| `observations.csv` | `instrument, contract, trading_date, segment, field, value, unit, basis, event_time, published_at, available_at, revision, source, source_version` |
| `rolls.csv` | `series, near, far, effective_from, effective_to, available_at, source, source_version` |
| `decisions.csv` | `decision_id, mode, trading_date, cutoff` |

- **Calendar.** List every date, including weekends. A closed date has one row with segment `all`, status `closed` and blank times. Where night sessions exist, each trading date states whether `night` was open or closed. Closing auctions belong inside `close_at`.
- **Observations.** `field` is `open`, `last` or `close`, where `close` ends one segment. `event_time` is when the trade happened, `published_at` when the source released it and `available_at` when you received it. Leave unknown times blank. Such rows are withheld. A blank `value` marks a known gap.
- **Comparable prices.** `basis` names the corporate-action adjustment. Both ends of a return must share `unit` and `basis`. `contract` is blank for equities.
- **Rolls.** Effective dates are trading dates, inclusive. End each mapping before the near contract expires.
- **Configuration.** Set `dataset`, `synthetic`, `decision_market`, `max_age_minutes`, `min_train`, `instruments` (instrument to market) and `tasks`. A task has `name`, `kind` and `domestic`, plus `members` for `equity_theme` or `series` for `futures_spread`. The generated file is a complete example.

X1 joins the JSON `signals` on `task` and `decision_id`. Require `status = ok`, and check `contract_version` and `synthetic` first. Event data must use the same cutoff and `tradable_from`.

## Limits

- No real prices, calendars or roll schedules have been collected. A later download cannot establish when a price was first available.
- The calendar is treated as known in advance. A closure announced at short notice would need its own availability time.
- The domestic baseline uses returns only. Volume, costs, currency moves, price limits and turnover are absent.
- A foreign session already open at the domestic close is excluded from the next window, so its remaining move is not used.
- A foreign session that ends exactly at the cutoff is `missing` until its close has been received.
- M2 covers one same-exchange calendar spread. Processing margins, cross-exchange spreads, next-quarter margins and within-industry rankings remain open.
- The 15-minute age limit and six-row warm-up in the fixture are illustrative.
