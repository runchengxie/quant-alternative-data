# R3 event availability audit

[简体中文](event-study.zh-CN.md) · [Backlog](todo.md)

Use a complete local [Research Desk](https://github.com/runchengxie/research-desk/blob/main/docs/company-events.md) export with --history and no cutoff or filters. Run `python3 -B -m src.quant_alternative_data event-study history.json calendar.json`. Keep inputs and results private. The smallest synthetic calendar is `{"market":"SSE","expected":["demo-01"],"calendar_start":"2026-02-01T00:00:00Z","opens":["2026-02-03T09:30:00+08:00"]}`. Supply a complete, licensed exchange schedule for the market and research interval. Gaps in the supplied schedule cannot be distinguished from holidays.

The event-study.v1 report uses the latest of publication, observation and effective times and the first strictly later open. Multiple corrections before that open collapse to the last available version. Coverage is the fraction of expected IDs with at least one aligned sample. Report missing IDs, missing times, revisions, publication proxies and out-of-calendar cases separately. Inspect delay_seconds and disputed before analysis. Date-end proxies never qualify. Retain prior exports to audit deletions.

Only after the coverage review, add `--forecasts predictions.json`. Supply a JSON array with id, version, sha256, trained, forecast, outcome (three offset timestamps), actual, baseline and augmented (finite numbers). Forecast after training and observation, before the open, with outcomes after the open. Positive MAE reduction means smaller absolute errors on the supplied pairs. Verify frozen models, outcomes, sample selection and calendar independently. Synthetic checks establish no investment result, industry coverage or ten-year history.

Collection remains separate. [SEC access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) requires identification and aggregate rate control. The existing per-client one-second spacing cannot coordinate machines. The [CNINFO](https://www.cninfo.com.cn/) index reader stops on refusals and Retry-After. No general harvesting or redistribution license was confirmed. Use authorized saved data only.
