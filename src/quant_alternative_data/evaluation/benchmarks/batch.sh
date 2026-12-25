#!/usr/bin/env bash
# Run from the private benchmark folder. Keep completed chunks across restarts.
set -euo pipefail
umask 077
tool=$1
case "$tool" in local|ashare|moqian|statements|docling) ;; *) exit 2;; esac
exec 9>"$tool.lock"
flock -n 9
for range in 0:4:repeat1 0:4:repeat2 0:40:pilot $(seq 40 50 1893); do
    if [[ "$range" == *:* ]]; then
        IFS=: read -r start end flag <<< "$range"
    else
        start=$range
        end=$((start+50))
        ((end<=1894)) || end=1894
        flag=$start
    fi
    file="$tool.$flag.jsonl"
    [[ ! -e "$file" ]] || continue
    [[ ! -e STOP ]] || exit 3
    tmp="$file.$$"
    python3 -B run.py "$tool" "$start" "$end" "$tmp.data"
    test "$(wc -l < "$tmp.data")" -eq "$((end-start))"
    mv "$tmp.data" "$file"
    echo "$tool $end $flag"
done
