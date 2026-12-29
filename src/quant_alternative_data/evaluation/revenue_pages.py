"""Re-read the original income statement pages offline with Apache PDFBox on Linux."""
import argparse
from collections import Counter
from functools import partial
from hashlib import file_digest, sha256, sha512
import json
import os
from pathlib import Path
import subprocess
import sys

from ..storage import git_marker
from .archive_growth import digest
from .layout_batch import publish
from .revenue_pairs import pinned, unique

# https://downloads.apache.org/pdfbox/3.0.8/pdfbox-app-3.0.8.jar.sha512
PDFBOX = ("768847238f683568507bf73570a2b6fedcbe58b25c7b4f97fba536ba110b290f"
          "e96ba065aed58629d41fb94857d76bc1978c2f31d294b553c69f287f71ee9600")
MAX_TEXT = 1024**2


def window(item, label, pages):
    first, last = int(item["heading_page"]), int(item["page"])
    if (label not in ("candidate", "split_page") or item["status"] != "candidate"
            or item["columns"] != "2" or not 1 <= first <= last <= pages
            or last - first != int(label == "split_page")):
        raise ValueError("Unexpected interval for the alternate reader")
    return dict(sha256=item["sha256"], first=first, last=last)


def select(job, columns, proof, excluded):
    docs = unique(pinned(job / "universe.csv", proof["universe"]), "sha256")
    receipts = unique(pinned(job / "receipts.csv", proof["receipts"]), "sha256")
    if set(docs) != set(receipts) or any(doc["code"] in excluded for doc in docs.values()):
        raise ValueError("Missing receipt or reserved issuer")
    entries = []
    for part in ("saved", "fresh"):
        key = "baseline-" + part
        original = unique([r for r in pinned(job / (key + ".csv"), proof[key])
                           if r["field"] == "revenue"], "sha256")
        key = "columns-" + part
        paired = unique(pinned(columns / (key + ".csv"), proof[key]), "sha256")
        if set(original) != set(paired) or set(paired) != {k for k, r in receipts.items() if r["status"] == part}:
            raise ValueError("Mismatched report list")
        for k, row in paired.items():
            if row["status"] in ("candidate", "split_page"):
                if not original[k]["layout_sha256"] == row["layout_sha256"] == receipts[k]["layout_sha256"]:
                    raise ValueError("Mixed layouts")
                entries.append((docs[k], window(original[k], row["status"], int(receipts[k]["pages"]))))
    # A new reading is most useful where the first readers had to stop.
    return sorted(entries, key=lambda entry: (entry[1]["first"] == entry[1]["last"], entry[1]["sha256"]))


def source(root, doc):
    name = Path(doc["path"])
    path = root / name
    size = int(doc["bytes"])
    if (name.is_absolute() or ".." in name.parts or not path.is_file() or path.resolve() != path
            or not 0 < size <= 128 * 1024**2 or path.stat().st_size != size):
        raise ValueError("Unexpected PDF path or size")
    stream = path.open("rb")
    try:
        if file_digest(stream, "sha256").hexdigest() != doc["sha256"]:
            raise ValueError("Unexpected PDF content")
        stream.seek(0)
        return stream
    except BaseException:
        stream.close()
        raise


def limits(size):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (22, 25))
    # bwrap stages the entire descriptor as a read-only file before starting Java.
    resource.setrlimit(resource.RLIMIT_FSIZE, (max(8 * 1024**2, size),) * 2)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def extract(stream, pages, jre, jar):
    # Only one checked file descriptor crosses the boundary. No archive directory,
    # private configuration or network is available to the reader.
    fd = stream.fileno()
    args = [
        "bwrap", "--unshare-all", "--new-session", "--die-with-parent", "--clearenv",
        "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/tmp", "--setenv", "LANG", "C.UTF-8",
        "--tmpfs", "/tmp", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin",
        "--proc", "/proc", "--dev", "/dev", "--chdir", "/tmp",
        "--ro-bind", str(jar), "/libpdf.jar", "--ro-bind", str(jre), "/runtime",
        "--ro-bind-data", str(fd), "/annual.pdf", "/runtime/bin/java",
        "-XX:ActiveProcessorCount=1", "-XX:+UseSerialGC", "-Xmx430m", "-Djava.awt.headless=true",
        "-Duser.home=/tmp", "-Dfile.encoding=UTF-8", "-jar", "/libpdf.jar", "export:text",
        "-sort", "-console", "-encoding=UTF-8", "-startPage=" + str(pages["first"]),
        "-endPage=" + str(pages["last"]), "-i=/annual.pdf",
    ]
    try:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, pass_fds=(fd,), capture_output=True,
                                preexec_fn=partial(limits, os.fstat(fd).st_size), timeout=36)
    except subprocess.TimeoutExpired:
        return "timeout", ""
    if result.returncode:
        if b"bwrap:" in result.stderr:
            raise RuntimeError("PDF reader isolation failed")
        return "reader_error", ""
    if len(result.stdout) > MAX_TEXT:
        return "oversize", ""
    return "ok", result.stdout.decode("utf-8")


def record(pages, status, text):
    return {**pages, "status": status, "text": text, "text_sha256": sha256(text.encode()).hexdigest()}


def verified(pages, path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 7 * MAX_TEXT:
        raise ValueError("Unexpected page receipt")
    row = json.loads(path.read_bytes())
    status, text = row["status"], row["text"]
    if (status not in {"ok", "timeout", "reader_error", "oversize"}
            or status != "ok" and text or len(text.encode()) > MAX_TEXT or row != record(pages, status, text)):
        raise ValueError("Inconsistent alternate reading")
    return row


def run(entries, root, out, jre, jar, identity, resume=False):
    import fcntl
    if root != root.resolve() or out != out.resolve() or any(git_marker(p) for p in (out, *out.parents)):
        raise ValueError("Use absolute, canonical paths and a private output outside Git")
    inputs = out / "inputs.json"
    final = out / "complete.json"
    if not resume:
        out.mkdir(mode=0o700)
        publish(inputs, json.dumps(identity, sort_keys=True).encode())
    if inputs.is_symlink() or not inputs.is_file() or json.loads(inputs.read_bytes()) != identity:
        raise ValueError("Reader or inputs changed")
    counts = Counter()
    receipts = {}
    failures = 0
    with inputs.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if final.exists() or final.is_symlink():
            raise ValueError("Completed run")
        for i, (doc, pages) in enumerate(entries, 1):
            if (out / "STOP").exists():
                raise InterruptedError("Stopped before next PDF")
            dest = out / (doc["sha256"] + ".json")
            with source(root, doc) as stream:
                if not dest.exists() and not dest.is_symlink():
                    row = record(pages, *extract(stream, pages, jre, jar))
                    publish(dest, json.dumps(row, sort_keys=True, ensure_ascii=False).encode())
            row = verified(pages, dest)
            receipts[doc["sha256"]] = digest(dest)
            counts[row["status"]] += 1
            failures = 0 if row["status"] == "ok" else failures + 1
            if failures >= 3:
                raise RuntimeError("Three consecutive reader failures")
            if i % 50 == 0:
                print(i, len(entries), dict(counts), file=sys.stderr, flush=True)
        publish(final, json.dumps(receipts, sort_keys=True).encode())
    return dict(counts)


def prepare(root, job, columns, output, runtime, jar, proof, excluded, resume=False):
    if (not jar.is_file() or jar.resolve() != jar or runtime.resolve() != runtime
            or sha512(jar.read_bytes()).hexdigest() != PDFBOX):
        raise ValueError("Use the official PDFBox 3.0.8 standalone JAR and canonical runtime")
    entries = select(job, columns, proof, excluded)
    identity = dict(reader=PDFBOX, java=digest(runtime / "bin/java"), modules=digest(runtime / "lib/modules"),
                    script=digest(Path(__file__)), inputs={k: proof[k] for k in
                    ("universe", "receipts", "baseline-saved", "baseline-fresh", "columns-saved", "columns-fresh")})
    return run(entries, root, output, runtime, jar, identity, resume)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "job", "columns", "output", "runtime", "jar"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--resume", action="store_true")
    args = cli.parse_args()
    from ..paths import REVENUE_PAIRS, REVENUE_CONTINUATIONS
    from ..research.cn_rd.holdout import frozen_sample, load_protocol

    proof = json.loads(REVENUE_PAIRS.read_bytes()) | json.loads(REVENUE_CONTINUATIONS.read_bytes())
    print(prepare(args.root, args.job, args.columns, args.output, args.runtime, args.jar,
                  proof, set(frozen_sample(load_protocol())), args.resume))


if __name__ == "__main__":
    main()
