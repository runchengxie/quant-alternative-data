#!/usr/bin/env bash
# Watch a single run until the four tools finish or until the local deadline.
set -euo pipefail
umask 077
for ((attempt=0; attempt<720; attempt++)); do
    [[ ! -e STOP ]] || exit 3
    python3 -B -m src.quant_alternative_data parser-benchmark "$Q" "$R" > "$R/status.$$.tmp"
    mv "$R/status.$$.tmp" "$R/status.json"
    if grep -q '"complete": true' "$R/status.json"; then
        sha256sum "$R"/*.jsonl "$Q/registry.csv" "$Q/extended.jsonl" "$R/checked.txt" "$R/status.json" > "$R/final.sha256"
        exit 0
    fi
    sleep 60
done
exit 4
