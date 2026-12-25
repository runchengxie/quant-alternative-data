# X1 · Overseas events and A-share links in semiconductor equipment

[简体中文](README.zh-CN.md) · [Research backlog](../docs/todo.md)

When an overseas chipmaker raises capital spending, does a disclosed supply relationship add anything to the sector's price move? This pilot builds the dated records and the comparison needed to ask. **It does not answer the question.** The only returns here are invented.

## Run

Python 3.11+ standard library, from the repository root:

```sh
python3 x1/compare.py x1/public.json --as-of 2026-12-25T09:00:00+08:00
python3 x1/compare.py x1/hynix-unreviewed.json --as-of 2026-12-25T09:00:00+08:00
python3 x1/compare.py x1/synthetic.json --as-of 2030-12-31T00:00:00+08:00
python3 -B -m unittest
```

## Public supplier evidence

[The 2025 annual report](https://static.cninfo.com.cn/finalpage/2026-04-16/1225108970.PDF#page=22) identifies KFMI as a supplier of sputtering targets to TSMC. The reporting period ends on 2025-12-31. The disclosure does not establish contract dates, order amounts or participation in equipment expansion. The record awaits review. The [initial budget and controls](../docs/markets.md) await review. The budget was recorded after the event window and produces no score.

## An expired event and an unknown relationship

[The unreviewed SK hynix case](hynix-unreviewed.json) preserves the source references and observation times recorded in commit `80fc196`. They have not been independently verified. The July event was first observed in December, after the seven-day window. At the cutoff above, the historical ACM Shanghai evidence is stale. The absence of a named customer in the Hwatsing report leaves the relationship unknown, so Hwatsing cannot serve as an unlinked control. Neither company contributes a score. The file contains no returns.

## Rules

- **Availability.** A record counts only when both publication and first observation precede the decision. A date without a time counts from the end of that day in the stated UTC offset. Records with no first observation are listed but never used.
- **Corrections.** The old version stands until the correction is available. Neither a correction nor a late observation restarts an event's window.
- **Validity.** An event stays active for 7 days after publication. A link is stale after its stated end date or once its evidence is more than 730 days old. Validity dates use the calendar date in China. Both windows are untested defaults, set with `--event-days` and `--link-days`.
- **Review.** Records without a reviewer are shown but add nothing to a score.

| State | Meaning |
|---|---|
| `linked` | A current, reviewed relationship has a defined direction for this event |
| `stale` | A relationship was disclosed but its evidence is too old or has ended |
| `unknown` | The relationship is missing, withheld, unreviewed, not yet valid or has no defined direction |
| `unlinked` | A reviewed search recorded `none_found`. Only these firms are controls |

A stale or unknown record outranks `none_found`, so a doubtful firm never becomes a control.

`relation` is the A-share firm's role relative to the overseas issuer. For an increase, the assumed directions are below. A decrease reverses them, and other combinations stay unknown.

| Event | A-share role | Channel | Direction |
|---|---|---|---|
| `capex` or `order_intake` | `supplier` | demand | + |
| `order_intake` | `competitor` | competition | − |

These are hypotheses. A rival's orders can also signal stronger demand for the whole sector.

## Three comparisons

| Model | Prediction |
|---|---|
| `price` | Overseas sector return |
| `event` | Price plus a fixed weight for every firm when an event is active |
| `relationship` | Price plus the same weight, signed by channel, for linked firms only |

All three score the same rows. The main result covers linked firms and unlinked controls. Stale, unknown and no-event rows are reported separately, as are missing and pending outcomes. The output gives mean absolute error and how often each model orders pairs of firms correctly on the same date. The default weight of 0.01 is arbitrary, not estimated.

[synthetic.json](synthetic.json) contains **invented** firms, events and returns that exercise each state, including a case where the assumed competitive effect is wrong. Its scores say nothing about markets.

## Gaps

- No reviewed real event or link, and no real unlinked control.
- No real returns, so no real comparison. This increment excludes market data.
- Missed events, false positives and delisted firms have not been measured.
