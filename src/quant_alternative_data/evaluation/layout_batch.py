"""Stage verified development layouts in a private Linux workspace. No network."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

from .archive_growth import digest, read, registry
from .filing_counts import join_audit
from .statement_recovery import extract, layout_file
from ..storage import git_marker

FIELDS = ["code", "year", "id", "sha256", "status", "layout_sha256", "pages", "processed_at"]
MAX_BYTES = 64 * 1024 * 1024


def publish(path, content):
    """Durable partials never substitute for a committed receipt."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.link(stream.name, path)
    finally:
        os.unlink(stream.name)


def materialize(root, out, doc):
    if (out / "STOP").exists():
        raise InterruptedError("Stopped between documents")
    layout = layout_file(out, doc)
    checkpoint = out / "receipts" / (doc["sha256"] + ".json")
    identity = {k: doc[k] for k in ("code", "year", "id", "sha256")}
    if checkpoint.is_symlink() or layout.is_symlink():
        raise ValueError("Unexpected symlink")
    if checkpoint.exists():
        saved = json.loads(checkpoint.read_bytes())
        if set(saved) != set(FIELDS) or not identity.items() <= saved.items():
            raise ValueError("Changed receipt identity")
        original = root / doc["path"]
        if original.resolve(strict=True) != original or digest(original) != doc["sha256"]:
            raise ValueError("Changed original")
        if saved["status"] == "ok":
            content = layout.read_bytes()
            if (sha256(content).hexdigest() != saved["layout_sha256"] or not content.endswith(b"\f")
                    or content.count(b"\f") != saved["pages"]):
                raise ValueError("Changed layout")
        elif (saved["status"] not in {"timeout", "reader_error", "oversize"}
              or saved["pages"] or saved["layout_sha256"] or layout.exists()):
            raise ValueError("Invalid failure receipt")
        return saved

    try:
        text = extract(root, doc)
        status = "ok" if len(text) <= MAX_BYTES else "oversize"
    except subprocess.TimeoutExpired:
        status = "timeout"
    except subprocess.CalledProcessError as error:
        if b"bwrap:" in (error.stderr or b""):
            raise
        status = "reader_error"
    result = dict(identity, status=status, pages=0, layout_sha256="")
    if status == "ok":
        if layout.exists():  # interrupted between layout and receipt
            if layout.read_bytes() != text:
                raise ValueError("Uncommitted layout differs")
        else:
            publish(layout, text)
        result.update(pages=text.count(b"\f"), layout_sha256=sha256(text).hexdigest())
    elif layout.exists():
        raise ValueError("Uncommitted layout requires inspection")
    result["processed_at"] = datetime.now(timezone.utc).isoformat()
    publish(checkpoint, json.dumps(result, sort_keys=True).encode())
    return result


def prepare(source, audit, root, out, expected, workers, resume=False):
    import fcntl

    if workers not in (1, 2):
        raise ValueError("Use one or two local readers")
    if (not root.is_dir() or root.resolve() != root or out.resolve() != out
            or any(git_marker(p) for p in (out, *out.parents))):
        raise ValueError("Use canonical paths outside Git")
    if digest(source) != expected:
        raise ValueError("Registry not approved for this run")
    audit_id = digest(audit)
    rows = list(registry(root, read(source), []))
    verified = join_audit(rows, read(audit))
    if any(r["status"] != "ok" for r in verified):
        raise ValueError("Incomplete PDF verification")
    docs = [r | {"id": v["id"]} for r, v in zip(rows, verified, strict=True)]
    identity = dict(registry=expected, audit=audit_id, files=len(rows),
                    reader=subprocess.check_output(["/usr/bin/pdftotext", "-v"], stderr=subprocess.STDOUT)
                    .decode().splitlines()[0], implementation=digest(Path(__file__)),
                    extraction=digest(Path(__file__).with_name("statement_recovery.py")))
    if digest(source) != expected:
        raise ValueError("Registry changed during read")
    final = out / "layouts.csv"
    if not resume:
        out.mkdir(mode=0o700)
        for name in ("receipts", "layout"):
            (out / name).mkdir(mode=0o700)
        publish(out / "inputs.json", json.dumps(identity, sort_keys=True).encode())
    elif (final.exists() or (out / "inputs.json").is_symlink()
          or any((out / name).is_symlink() or not (out / name).is_dir() for name in ("receipts", "layout"))
          or json.loads((out / "inputs.json").read_bytes()) != identity):
        raise ValueError("Finished run or changed inputs")

    fd = os.open(out, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        results = []
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for start in range(0, len(docs), workers):
                pending = [pool.submit(materialize, root, out, d) for d in docs[start:start+workers]]
                results.extend(task.result() for task in pending)
                if len(results) % 100 == 0:
                    print(f"checked {len(results)} / {len(docs)}", file=sys.stderr, flush=True)
        if digest(source) != expected or digest(audit) != identity["audit"]:
            raise ValueError("Manifest changed during run")
        if not any(row["status"] == "ok" for row in results):
            raise ValueError("No readable PDFs")
        with NamedTemporaryFile(dir=out, mode="w", encoding="utf-8", newline="", delete=False) as stream:
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerows(results)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(stream.name, final)
        finally:
            os.unlink(stream.name)
        return digest(final)
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("registry", "audit", "root", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--registry-sha256", required=True)
    parser.add_argument("--workers", type=int, default=1, choices=[1, 2])
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    print(prepare(args.registry, args.audit, args.root, args.output, args.registry_sha256,
                  args.workers, args.resume))


if __name__ == "__main__":
    main()
