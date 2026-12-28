"""Watch a live sec-batch event stream on this computer. Never initiate a download."""
import argparse
import json
from pathlib import Path
import re
import time
import subprocess
import sys

from .sec_batch import ACTIONS


def alert(message, desktop):
    print("\a" + message, file=sys.stderr, flush=True)
    if desktop:
        try:
            subprocess.run(["notify-send", "--urgency=critical", "--app-name=Filing Atlas",
                            "SEC batch needs attention", message],
                           timeout=5, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            print("Desktop alert unavailable. See terminal above.", file=sys.stderr)


def watch(stream, desktop=False):
    """Only display validated fields. SSH banners and exception details are untrusted."""
    last = None
    count = 0
    try:
        for line in stream:
            if len(line) > 4096:
                continue
            try:
                event = json.loads(line)
            except (ValueError, RecursionError):
                continue
            if not isinstance(event, dict):
                continue
            state = event.get("state")
            done, total = event.get("done"), event.get("total")
            if type(done) is not int or type(total) is not int or not 0 <= done <= total <= 200:
                continue
            cik = event.get("cik")
            if cik is not None and not re.fullmatch("[0-9]{10}", str(cik)):
                continue
            progress = f"{done}/{total}" + (f" CIK {cik}" if cik else "")
            if state == "complete" and done == total and total:
                print("Complete", progress, flush=True)
                return 0
            if state == "blocked":
                reason = event.get("reason")
                action = ACTIONS.get(reason, "Inspect status.json.") if isinstance(reason, str) else "Inspect status.json."
                code, wait = event.get("http"), event.get("seconds")
                http = f" HTTP {code}" if type(code) is int and 100 <= code <= 599 else ""
                delay = f" Wait at least {wait}s." if type(wait) is int and wait > 0 else ""
                alert(f"Paused {progress}.{http} {action}{delay}", desktop)
                return 2
            if state in ("running", "saved", "retry"):
                last = progress
                seconds = event.get("seconds")
                if state == "retry" and type(seconds) is int and 0 < seconds <= 120:
                    print(f"Retry in {seconds}s", progress, flush=True)
                elif done > count:
                    print("Saved", f"{done}/{total}", flush=True)
                    count = done
    except (OSError, UnicodeError):
        pass
    alert("Progress stream lost" + (f" at {last}" if last else "") +
          ". Check remote status.json before restarting.", desktop)
    return 3


def follow(root, pause=2):
    """Sample the active writer's status, including when attached after a reconnect."""
    import fcntl
    last = None
    with (root / "batch.lock").open("r") as lock:
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
                active = False
            except BlockingIOError:
                active = True
            if not active:
                fcntl.flock(lock, fcntl.LOCK_UN)
            status = root / "status.json"
            if status.is_file() and not status.is_symlink() and status.stat().st_size <= 4096:
                item = json.loads(status.read_bytes())
                if not isinstance(item, dict):
                    return
                if item != last:
                    last = item
                    if item.get("state") in ("complete", "blocked") and active:
                        # A new writer can be checking receipts from a previous run.
                        last = None
                    else:
                        yield json.dumps({k: item[k] for k in (
                            "state", "done", "total", "cik", "reason", "http", "seconds") if k in item})
            if not active:
                return
            time.sleep(pause)


def relay(root):
    try:
        for line in follow(root):
            print(line, flush=True)
    except (OSError, ValueError, ImportError):
        return 3
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--relay", type=Path, metavar="ARCHIVE", help="Forward an existing batch status as JSON")
    mode.add_argument("--desktop", action="store_true", help="Also notify this Linux desktop via notify-send")
    args = parser.parse_args()
    sys.exit(relay(args.relay) if args.relay else watch(sys.stdin, args.desktop))


if __name__ == "__main__":
    main()
