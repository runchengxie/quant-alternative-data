# Download a reviewed list of SEC financial statements

[简体中文](sec-batch.zh-CN.md) · [Filing indexes](filings.md) · [SEC API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) · [Fair access](https://www.sec.gov/about/developer-resources)

Use `sec-batch` on Linux for one authorized list of [CompanyFacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) snapshots. Each JSON file holds one reporting entity’s financial facts across filings. Check original accession, reporting period and filing date separately before counting annual observations. This command does not retrieve 10-K documents, restart other sources or install a schedule.

## Start once

Check the mounted disk first. Set `BATCH` to a dedicated, existing absolute directory outside Git on that disk. Use the canonical path and private permissions. Set `PLAN` to a reviewed text file with one ten-digit CIK per line, including leading zeros. Supply 1–200 unique entries. Set `SEC_IDENTITY` privately in the downloading process to your name and contact email. Coordinate with any other SEC users on the same network. The writer lock covers only this directory.

~~~sh
umask 077
set -o pipefail
python3 -B -m src.quant_alternative_data sec-batch \
  --plan "$PLAN" --archive "$BATCH" |
  python3 -B -m src.quant_alternative_data sec-watch --desktop
~~~

The batch takes a snapshot of the ordered list in `batch.txt`. Each request targets only the SEC CompanyFacts endpoint. Allow at least 3.1 seconds before each new issuer. Network errors, short reads and HTTP 500, 502, 503 and 504 have a three-attempt limit. The two waits are at least 5 and 10 seconds. A longer valid Retry-After takes precedence. A delay over 120 seconds or an unrecognized value stops the batch. HTTP 403 and 429, redirects, invalid content and certificate errors stop immediately. A 64 MiB response limit and 100 GiB free-space reserve apply. The network timeout applies per blocking operation.

## When to intervene

| Signal | Action |
|---|---|
| `retry` | Let the current writer finish its bounded retries. |
| `blocked`, watcher exit 2 | Read `status.json` for the CIK, completed count, reason, HTTP code if available and suggested action. Check access or storage before resuming. |
| Stream lost, watcher exit 3 | Reconnect to the archive first. The download may still be running. |
| `complete`, watcher exit 0 | Verify the expected filings and coverage before using the data. |

Create an empty `STOP` in the batch directory to prevent the next request. An in-flight response can finish. Keep the marker until the reason has been resolved. After review, remove your marker and rerun the same command with `--resume` on the **downloader**. A recorded server delay must elapse first. Preserve both `events.jsonl` and `status.json`. Never restart a refused request on another route.

The watcher needs an open event stream. It sounds a terminal bell on intervention. The optional `--desktop` requests a local Linux notification with `notify-send`. A graphical session and notification service are required. Without those, read the terminal. No messages are sent to external accounts. There is no unattended monitoring after the watcher exits. A stuck connection may delay an alert until the stream closes.

## Reconnect from another computer

Use a trusted checkout on both machines. Run the following from the local repository. Set `HOST` locally and make sure the remote login shell resolves `CODE_ROOT` and the same absolute `BATCH` path. A local shell variable is not automatically exported to SSH. The relay reads the current status and checks the writer lock. It may skip brief intermediate events.

~~~sh
set -o pipefail
ssh -o ServerAliveInterval=20 -o ServerAliveCountMax=3 "$HOST" \
  "bash -lc 'cd \"\$CODE_ROOT/quant/quant-fundamental-research\" && python3 -B -m src.quant_alternative_data sec-watch --relay \"\$BATCH\"'" |
  python3 -B -m src.quant_alternative_data sec-watch --desktop
~~~

## Check the files

`facts/CIK##########.json` and its `.json.meta` receipt use the existing [Java reader](../src/java/src/main/java/filings/us/CompanyFacts.java) format. The receipt records the exact source URL, UTC receipt time, size and SHA-256. Receipt time describes this copy only. A restart verifies existing pairs before requesting missing entries. A mismatched plan, unexpected file, missing saved pair or interrupted two-file publication requires inspection. Preserve that archive and use a fresh directory for a new snapshot.

Run `python3 -B -m unittest tests.test_sec_batch tests.test_sec_watch` offline.
