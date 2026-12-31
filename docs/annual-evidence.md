# Check annual report evidence in Research Desk

[简体中文](annual-evidence.zh-CN.md) · [Inventory](inventory.md) · [Order disclosures](inventory-mix.md) · [Availability audit](event-study.md)

Use `annual-evidence` for a second reading of 40 reports covering fiscal closes in 2018–25. It produces 48 private summaries with issuer links and one-based PDF pages. None has a verified observation time. All remain outside historical samples.

| Series | Records | What the report supports |
| --- | ---: | --- |
| Closing inventory | 40 | Eight balances each for Nintendo, Tokyo Electron, Advantest, Lenovo and Xiaomi |
| Orders and backlog | 5 | Advantest's annual orders and closing backlog through March 2022 |
| Amounts omitted | 3 | Advantest stopped listing these amounts in the March 2023–25 reports. Do not enter zero. |

## Open an isolated review

Use Python 3.11+ and a trusted [Research Desk checkout](https://github.com/runchengxie/research-desk/blob/main/docs/company-events.md) with Node 24.22.2+ and dependencies installed. Set `RESEARCH_DESK_CHECKOUT` to that checkout. Run this block from the quant-fundamental-research root. Before running it, configure the local archive as described in the [local archive guide](local-archive.md). The block asks `archive path` for the archive directory; if that lookup fails, it stops instead of writing to an empty path. It prints the new private directory last. Keep the private directory outside both repositories. No report downloads or external services are needed.

```sh
(
set -eu
umask 077
ARCHIVE=$(python3 -B -m src.quant_alternative_data archive path) || exit 1
mkdir -p "$ARCHIVE/tasks"
RUN=$(mktemp -d "$ARCHIVE/tasks/annual-review.XXXXXXXX")
script="$RESEARCH_DESK_CHECKOUT/packages/editorial-workbench/scripts/company-events.ts"
python3 -B -m src.quant_alternative_data annual-evidence > "$RUN/batch.json"
node "$script" --store "$RUN/annual.sqlite" --import "$RUN/batch.json"
node "$script" --store "$RUN/annual.sqlite" --import "$RUN/batch.json"
node "$script" --store "$RUN/annual.sqlite" --as-of 2030-01-01T00:00:00Z
node "$script" --store "$RUN/annual.sqlite" --export-review > "$RUN/review.json"
node "$script" --store "$RUN/annual.sqlite" --export-history > "$RUN/history.json"
printf '%s\n' "$RUN"
)
```

Expect 48 inserts, then 48 duplicates. The cutoff query returns zero even in 2030. As an administrator, open `review.json` at `/admin/company-evidence`. Choose `JP.6857` and compare the five order reports with the three omissions. Choose `HK.00992` to check eight Lenovo balances. Search the claim ID for a single fiscal close, for example `annual.JP.6857.2022-03-31.orders`.

The timeline uses the date of the balance only for inventory. Annual orders cover a period, so the summary states the fiscal close and leaves the event day empty. Use the notes to check the local filing date and accounting changes. The Hong Kong filing number identifies the exchange disclosure. The page refers to the linked issuer copy, which can be a different language. Tokyo Electron's balance is the sum of three lines. The excerpt keeps all three integers. Units are millions of yen (`JPY_m`), thousands of US dollars (`USD_k`) or thousands of yuan (`CNY_k`).

## Before using a figure

Each excerpt is a summary assembled from reviewed fields. Its highlighted phrase comes from the summary. Open the indicated edition separately under your source permissions to verify the original wording. No PDF text, file digest, inferred shipment, later sales or outcome label is exported. A closing balance or order does not establish delivery.

The filing date alone cannot establish when this copy was available. Publication, first observation and effective timestamps stay null. The review contains private text. Only the text-free `history.json` goes to the [audit](event-study.md). Its `manifest.sha256` must equal the review's `history_sha256`. The offline handoff test checks 32 Japanese and 16 Hong Kong claims against separate synthetic calendars. Neither supplies evidence of real trading sessions.

Keep the first import. If evidence changes, append a reviewed version in Research Desk with the same ID and actual timing evidence, then re-export both files. A changed version 1 conflicts with the original. Quantamental Research owns the checked facts and study inputs. Research Desk owns editorial changes and counterevidence.
