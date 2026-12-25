"""One bounded FY2025 follow-up. The caller supplies audited records and a fresh archive."""
from datetime import datetime, timezone
import json
import shutil
import time

from . import cn_pdf
from ..storage import git_marker
from ..research.cn_rd.holdout import frozen_sample, load_protocol

LIMIT = 5483


def ready(progress):
    """Only an explicitly successful predecessor may release this batch."""
    if progress.get("error") or progress["state"] not in {"complete", "pdf", "index"}:
        raise ValueError("Prior run stopped or unknown")
    if progress["state"] != "complete":
        return False
    if progress["unique"] != 10000 or progress["index_queries"] != LIMIT:
        raise ValueError("Prior run incomplete")
    return True


def collect(rows, output, known, checkpoint, sleep=time.sleep):
    """Never resume a stopped batch automatically. Keep each completed receipt."""
    excluded = set(frozen_sample(load_protocol()))
    if any(r["status"] == "pending" or r["code"] in excluded for r in rows):
        raise ValueError("Incomplete or excluded plan")
    targets = [r for r in rows if r["status"] == "missing_original"]
    if (len(rows) > LIMIT or len({r["code"] for r in rows}) != len(rows)
            or len({r["announcement_id"] for r in targets}) != len(targets)):
        raise ValueError("Excess or repeated targets")
    if not output.is_absolute() or output.resolve() != output:
        raise ValueError("Expected a canonical task path")
    if any(git_marker(p) for p in (output, *output.parents)):
        raise ValueError("Output must be outside Git")
    root = output/"pdf"
    for r in targets:
        if r["year"] != "2025" or not r["adjunct_path"].startswith("finalpage/2026-"):
            raise ValueError("Wrong fiscal year or window")
        cn_pdf.locate(r, root)
    root.mkdir()
    progress = dict(planned=len(targets), received=0, unique=0, bytes=0)
    checkpoint("running", progress)
    with (output/"events.jsonl").open("x") as log:
        for row in targets:
            sleep(2.2)
            if (output/"STOP").exists() or shutil.disk_usage(output).free < 100 * 1024**3:
                raise RuntimeError("Stop or disk reserve")
            receipt = cn_pdf.fetch(row, root)
            number, url, path = cn_pdf.locate(row, root)
            if cn_pdf.verify(number, url, path)["sha256"] != receipt["sha256"]:
                raise ValueError("Receipt mismatch")
            digest = receipt["sha256"]
            new = digest not in known
            known.add(digest)
            progress["received"] += 1
            progress["unique"] += int(new)
            progress["bytes"] += receipt["bytes"]
            print(json.dumps(dict(code=row["code"], year=row["year"], unique=new,
                                  checked_at=datetime.now(timezone.utc).isoformat(),
                                  **receipt)), file=log, flush=True)
            checkpoint("running", progress)
    checkpoint("complete", progress)
