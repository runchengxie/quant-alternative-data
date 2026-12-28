"""Download one fixed list of SEC CompanyFacts snapshots. Linux, one writer per task."""
import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from http.client import IncompleteRead, HTTPException
import json
import math
import os
from pathlib import Path
import re
import shutil
import ssl
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request

from ..storage import git_marker
from .sec_collect import Client, MAX_BYTES, TIMEOUT

BASE = "https://data.sec.gov/api/xbrl/companyfacts/"
RESERVE = 100 * 1024**3
ACTIONS = {
    "access": "Review SEC access and rate limits before resuming.",
    "wait": "Check Retry-After and service availability before resuming.",
    "network": "Check network and service health before resuming.",
    "response": "Check the response type, filing identity and size.",
    "archive": "Inspect the plan, receipts and local files. Keep originals.",
    "space": "Check the archive mount and 100 GiB reserve.",
    "stop": "Review the STOP marker before resuming.",
    "identity": "Check the private SEC_IDENTITY setting.",
    "busy": "Check the other writer or archive permissions.",
    "interrupted": "Check the last receipt before resuming.",
}


class Halt(Exception):
    def __init__(self, reason, code=None, delay=None):
        self.reason, self.code, self.delay = reason, code, delay
        super().__init__(reason)


def now():
    return datetime.now(timezone.utc).isoformat()


def required(ok, reason="archive"):
    if not ok:
        raise Halt(reason)


def delay(value):
    if value is None:
        return 0
    try:
        if re.fullmatch("[0-9]{1,9}", value):
            return int(value)
        when = parsedate_to_datetime(value)
        if when.tzinfo is not None:
            return max(0, math.ceil(when.timestamp() - time.time()))
    except (ValueError, OverflowError, TypeError, OSError):
        pass
    raise Halt("wait")


def attempt(client, url):
    try:
        with client.opener.open(Request(url, headers=client.headers), timeout=TIMEOUT) as r:
            required(r.status == 200 and r.geturl() == url and
                     r.headers.get_content_type() == "application/json", "response")
            size = r.headers.get("Content-Length")
            if size is not None:
                required(re.fullmatch("[0-9]{1,10}", size) and int(size) <= MAX_BYTES, "response")
            body = r.read(MAX_BYTES + 1)
            required(len(body) <= MAX_BYTES, "response")
            if size is not None and len(body) != int(size):
                raise IncompleteRead(body)
            return body
    except HTTPError as error:
        error.close()
        if error.code not in (500, 502, 503, 504):
            raise Halt("access", error.code, delay(error.headers.get("Retry-After"))) from None
        wait = delay(error.headers.get("Retry-After"))
        if wait > 120:
            raise Halt("wait", error.code, wait)
        raise Halt("network", error.code, wait) from None
    except (OSError, HTTPException) as error:
        cause = error.reason if isinstance(error, URLError) else error
        if isinstance(cause, ssl.SSLError):
            raise Halt("access") from None
        raise Halt("network") from None


def validate(raw, cik):
    try:
        item = json.loads(raw)
        required(isinstance(item, dict) and str(item.get("cik")) in (cik, str(int(cik))) and
                 isinstance(item.get("facts"), dict) and item["facts"], "response")
    except (ValueError, RecursionError):
        raise Halt("response") from None


def receipt(raw, name, received):
    return dict(url=BASE + name, received_at=received, bytes=len(raw), sha256=sha256(raw).hexdigest())


def verify(folder, name):
    data, meta = folder / name, folder / (name + ".meta")
    required(all(f.is_file() and not f.is_symlink() for f in (data, meta)))
    required(data.stat().st_size <= MAX_BYTES and meta.stat().st_size <= 4096)
    info = json.loads(meta.read_bytes())
    required(isinstance(info, dict) and isinstance(info.get("received_at"), str))
    stamp = datetime.fromisoformat(info["received_at"])
    required(stamp.tzinfo is not None and stamp <= datetime.now(timezone.utc))
    raw = data.read_bytes()
    required(info == receipt(raw, name, info["received_at"]))
    validate(raw, name[3:13])


def publish(folder, name, raw):
    validate(raw, name[3:13])
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        path = Path(tmp)
        (path / name).write_bytes(raw)
        meta = name + ".meta"
        (path / meta).write_text(json.dumps(receipt(raw, name, now())))
        verify(path, name)
        # Hard links never replace a previous snapshot. A partial pair blocks resume.
        for key in (name, meta):
            os.link(path / key, folder / key)
    verify(folder, name)


def atomic(root, name, data):
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
        f.write(data)
    os.replace(f.name, root / name)


def run(root, plan, resume=False):
    import fcntl
    required(root.is_absolute() and root.resolve() == root and root.is_dir())
    required(not any(git_marker(p) for p in (root, *root.parents)))
    with os.fdopen(os.open(root / "batch.lock", os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600), "wb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Halt("busy") from None
        return collect(root, plan, resume)


def collect(root, plan, resume):
    status = root / "status.json"
    progress = dict(done=0, total=0, cik=None)

    def report(state, **details):
        line = json.dumps(dict(**progress, state=state, at=now(), **details)) + "\n"
        atomic(root, "status.json", line.encode())
        with os.fdopen(os.open(root / "events.jsonl", os.O_APPEND | os.O_CREAT |
                              os.O_WRONLY | os.O_NOFOLLOW, 0o600), "a") as log:
            log.write(line)
        print(line, end="", flush=True)

    def guard():
        required(not os.path.lexists(root / "STOP"), "stop")
        required(shutil.disk_usage(root).free >= RESERVE + MAX_BYTES, "space")

    if os.path.lexists(status):
        required(not status.is_symlink() and status.is_file())
        previous = json.loads(status.read_bytes())
        required(isinstance(previous, dict))
        if not resume:
            required(previous.get("state") == "complete", "interrupted")
        wait = previous.get("seconds")
        if type(wait) is int and wait > 0:
            stamp = datetime.fromisoformat(previous["at"])
            required(stamp.tzinfo is not None)
            required(time.time() >= stamp.timestamp() + wait, "wait")
    # A previously saved receipt may not silently disappear from a snapshot.
    recorded = set()
    events = root / "events.jsonl"
    if os.path.lexists(events):
        required(events.is_file() and not events.is_symlink())
        with events.open() as history:
            for line in history:
                event = json.loads(line)
                required(isinstance(event, dict))
                if event["state"] == "saved":
                    recorded.add(event["cik"])
    try:
        ids = plan.read_text(encoding="ascii").splitlines()
        required(0 < len(ids) <= 200 and len(set(ids)) == len(ids))
        required(all(re.fullmatch("[0-9]{10}", c) and int(c) > 0 for c in ids))
        progress["total"] = len(ids)
        frozen = root / "batch.txt"
        folder = root / "facts"
        expected = ("\n".join(ids) + "\n").encode()
        if os.path.lexists(frozen):
            required(frozen.is_file() and not frozen.is_symlink() and frozen.read_bytes() == expected)
        else:
            required(not recorded and not os.path.lexists(folder))
            atomic(root, "batch.txt", expected)
        folder.mkdir(exist_ok=True)
        required(not folder.is_symlink())
        names = ["CIK" + c + ".json" for c in ids]
        existing = {p.name for p in folder.iterdir()}
        required(existing <= set(names + [n + ".meta" for n in names]))
        required(all("CIK" + cik + ".json" in existing for cik in recorded))
        pending = []
        for name in names:
            progress["cik"] = name[3:13]
            if name in existing or name + ".meta" in existing:
                verify(folder, name)
                progress["done"] += 1
            else:
                pending.append(name)
        if pending:
            progress["cik"] = pending[0][3:13]
            guard()
            try:
                client = Client(os.getenv("SEC_IDENTITY"))
            except ValueError:
                raise Halt("identity") from None
        for name in pending:
            progress["cik"] = name[3:13]
            report("running")
            time.sleep(3.1)
            for number in range(1, 4):
                guard()
                try:
                    raw = attempt(client, BASE + name)
                    break
                except Halt as err:
                    if err.reason != "network" or number == 3:
                        raise
                    wait = max(5 * 2**(number - 1), err.delay or 0)
                    report("retry", attempt=number, seconds=wait, http=err.code)
                    time.sleep(wait)
            publish(folder, name, raw)
            progress["done"] += 1
            report("saved")
        progress["cik"] = None
        report("complete")
        return 0
    except (Halt, OSError, ValueError, KeyboardInterrupt) as exc:
        err = exc if isinstance(exc, Halt) else Halt(
            "interrupted" if isinstance(exc, KeyboardInterrupt) else "archive")
        report("blocked", reason=err.reason, http=err.code, seconds=err.delay, action=ACTIONS[err.reason])
        raise err from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True, help="Existing dedicated directory outside Git")
    parser.add_argument("--plan", type=Path, required=True, help="One 10-digit CIK per line")
    parser.add_argument("--resume", action="store_true", help="Acknowledge a previously interrupted batch")
    args = parser.parse_args()
    try:
        return run(args.archive, args.plan, args.resume)
    except (Halt, OSError, ValueError, KeyError, TypeError, ImportError) as e:
        reason = e.reason if isinstance(e, Halt) else "archive"
        print("\aSEC batch stopped. " + ACTIONS[reason], file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
