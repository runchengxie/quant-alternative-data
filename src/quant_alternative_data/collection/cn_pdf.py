"""Archive the PDF of one CNINFO announcement.

    from src.quant_alternative_data.collection.cn_pdf import fetch
    result = fetch(record, Path("/absolute/archive"))

`record` is one dict from `cninfo_index.parse`. The root must be outside any Git checkout. Each
announcement gets ROOT/finalpage/YYYY-MM-DD/ID/ holding the untouched ID.PDF and receipt.json.
The folder appears in one step, so a PDF never exists without its receipt.

* A call makes at most one request and never retries. Any failure raises ValueError or OSError
  and stores no document. Stop the series on an exception; do not skip past a refusal.
* An existing folder is checked again without a request, and is never replaced or repaired.
* The result is the receipt plus `path` and `downloaded`. Pause between calls when `downloaded`
  is true: this function does not pace requests.
* TIMEOUT limits each network wait. DEADLINE limits the whole body and is checked between reads.
* The PDF check covers its first bytes and final marker, not whether every page can be read.
* `retrieved_at` is when this copy was received. Neither it nor the date in the path shows when
  the announcement became public.
"""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError
import urllib.request

from ..paths import ROOT as REPO
from ..storage import git_marker
from .archive import NoRedirect
from .cn_collect import encode, read, save

BASE = "https://static.cninfo.com.cn/"
PATH = re.compile(r"finalpage/([0-9]{4}-[0-9]{2}-[0-9]{2})/([1-9][0-9]{0,19})\.(?:PDF|pdf)")
MAX_BYTES = 128 * 1024 * 1024
TIMEOUT, DEADLINE = 45, 300


def reference(record):
    """Validate a saved record and return its ID, PDF URL and directory date."""
    path = record.get("adjunct_path") if isinstance(record, dict) else None
    match = PATH.fullmatch(path) if isinstance(path, str) else None
    if not match or record.get("announcement_id") != match[2]:
        raise ValueError("Expected adjunct_path finalpage/YYYY-MM-DD/announcement_id.PDF or .pdf")
    date.fromisoformat(match[1])
    return match[2], BASE + path, match[1]


def locate(record, root):
    """Return (announcement ID, URL, folder) after checking the record and root."""
    number, url, day = reference(record)
    if not isinstance(root, Path) or not root.is_absolute():
        raise ValueError("Root must be an absolute Path")
    folder = root.resolve() / "finalpage" / day / number
    if folder.resolve() != folder:
        raise ValueError(f"Symlink inside the archive: {folder}")
    if any(parent == REPO or git_marker(parent) for parent in (folder, *folder.parents)):
        raise ValueError("Root must be outside any Git checkout")
    return number, url, folder


def download(url):
    request = urllib.request.Request(url, headers={
        "Accept": "application/pdf", "User-Agent": "quant-fundamental-research/0.1"})
    deadline = time.monotonic() + DEADLINE
    raw = bytearray()
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=TIMEOUT) as response:
            if response.status != 200:
                raise ValueError(f"{url}: stopped on HTTP {response.status}")
            length = response.headers.get("Content-Length")
            if length is not None and not re.fullmatch(r"[0-9]{1,18}", length):
                raise ValueError(f"{url}: invalid Content-Length")
            if length is not None and int(length) > MAX_BYTES:
                raise ValueError(f"{url}: response is too large")
            while chunk := response.read1(1 << 16):
                raw += chunk
                if len(raw) > MAX_BYTES:
                    raise ValueError(f"{url}: response is too large")
                if time.monotonic() > deadline:
                    raise ValueError(f"{url}: download took too long")
    except HTTPError as error:
        error.close()
        raise ValueError(f"{url}: stopped on HTTP {error.code}") from error
    except (OSError, HTTPException) as error:
        raise ValueError(f"{url}: connection failed: {error!r}") from error
    if length is not None and int(length) != len(raw):
        raise ValueError(f"{url}: truncated response")
    return bytes(raw)


def describe(number, url, raw, retrieved_at):
    """Check the PDF bytes and return their receipt."""
    if not re.match(rb"%PDF-[0-9]\.[0-9]", raw):
        raise ValueError(f"{url}: no PDF signature")
    if not raw.endswith(b"%%EOF", 0, len(raw.rstrip(b"\0\t\n\f\r "))):
        raise ValueError(f"{url}: no final PDF end marker")
    return dict(announcement_id=number, url=url, bytes=len(raw),
                sha256=sha256(raw).hexdigest(), retrieved_at=retrieved_at)


def verify(number, url, folder):
    """Return the saved receipt if the folder still matches it exactly."""
    raw, saved = read(folder / f"{number}.PDF"), read(folder / "receipt.json")
    if raw is None or saved is None or len(list(folder.iterdir())) != 2:
        raise ValueError(f"Incomplete or unexpected files: {folder}")
    receipt = json.loads(saved)
    moment = receipt.get("retrieved_at") if isinstance(receipt, dict) else None
    if (not isinstance(moment, str)
            or datetime.fromisoformat(moment).utcoffset() != timedelta(0)
            or receipt != describe(number, url, raw, moment)):
        raise ValueError(f"Saved PDF does not match its receipt: {folder}")
    return receipt


def fetch(record, root):
    """Archive one announcement's PDF, or check the copy already saved."""
    number, url, folder = locate(record, root)
    new = not folder.exists()
    if new:
        raw = download(url)
        receipt = describe(number, url, raw,
                           datetime.now(timezone.utc).isoformat(timespec="seconds"))
        folder.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".partial-", dir=folder.parent) as temporary:
            draft = Path(temporary) / number
            draft.mkdir()
            save(draft / f"{number}.PDF", raw)
            save(draft / "receipt.json", encode(receipt))
            os.rename(draft, folder)
    else:
        receipt = verify(number, url, folder)
    return dict(receipt, path=str(folder / f"{number}.PDF"), downloaded=new)
