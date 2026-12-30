"""Recheck R&D page agreement or image transcription. Offline, sealed development sample only."""

import argparse
import json
import os
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

from ..paths import RD_COVERAGE, RD_PAGES
from ..storage import git_marker
from . import rd_grid_counts as counts
from . import rd_isolated, rd_review
from .layout_batch import publish
from .rd_inventory import fresh, holdout
from .revenue_continuations import locked
from .revenue_pairs import unique


def inputs(folder, proof, baseline):
    # The two sealed inputs were built after the full archive join. Recheck the
    # reservation and draw independently before reading any original bytes.
    protocol = holdout.load_protocol()
    if holdout.digest(holdout.PROTOCOL) != baseline["protocol"] or proof["sample"] != baseline["draw"]:
        raise ValueError("Protocol or draw changed")
    excluded = set(holdout.frozen_sample(protocol))
    docs = locked(folder / "reports.json", proof["reports"])
    if len(excluded) != 10 or any(d["code"] in excluded for d in docs):
        raise ValueError("Invalid sample boundary")
    sample = locked(folder / "sample.json", proof["sample"])
    if sample != rd_review.draw(docs):
        raise ValueError("Draw differs from the pinned population")
    return unique(docs, "sha256"), sample


def original(root, doc):
    name = Path(doc["path"])
    path = root / name
    if (
        name.is_absolute()
        or ".." in name.parts
        or not path.is_file()
        or path.resolve() != path
        or not 0 < path.stat().st_size <= 128 * 1024**2
    ):
        raise ValueError("Unexpected PDF location or size")
    data = path.read_bytes()
    if sha256(data).hexdigest() != doc["sha256"]:
        raise ValueError("Original PDF changed")
    return data


def stopped(out):
    if (out / "STOP").exists() or (out.parent / "STOP").exists():
        raise InterruptedError("Stopped at a page batch boundary")


@contextmanager
def receipts(folder, generate=False, resume=False):
    import fcntl

    if folder.resolve() != folder or any(git_marker(p) for p in (folder, *folder.parents)):
        raise ValueError("Use a canonical private directory outside Git")
    if generate and not resume:
        fresh(folder)
    if generate and folder.stat().st_mode & 0o077:
        raise ValueError("Use a private output directory")
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, (fcntl.LOCK_EX if generate else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        stopped(folder)
        yield
    finally:
        os.close(fd)


def contents(folder, names):
    actual = set()
    for p in folder.iterdir():
        if p.name == "STOP":
            raise InterruptedError("Stopped before verifying")
        if p.is_symlink() or p.name not in names:
            raise ValueError("Unexpected receipt or link")
        actual.add(p.name)
    if actual != names:
        raise ValueError("Incomplete private receipts")


def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2 * 1024**2:
        raise ValueError("Missing or invalid receipt")
    return json.loads(path.read_bytes())


def inspect_grids(root, docs, sample, out, proof, args=None):
    records = {}
    for item in sample:
        stopped(out)
        key = item["sample"]
        doc = docs[item["sha256"]]
        raw = original(root, doc)
        path = out / (key + ".json")
        if args and not path.exists():
            pages = rd_isolated.extract(args, raw, item["pages"])
            receipt = {
                "sha256": item["sha256"],
                "pages": item["pages"],
                "reader": proof["grid"],
                "status": "ok",
                "checks": pages,
            }
            counts.match(doc, receipt, proof["grid"])
            publish(path, counts.encoded(receipt))
        records[key] = load(path)
    contents(out, {key + ".json" for key in records})
    return counts.grids(docs, sample, records, proof["grid"])


def inspect_images(root, docs, out, proof, args=None):
    records = {}
    for key in sorted(k for k, d in docs.items() if d["status"] == "blank"):
        stopped(out)
        doc = docs[key]
        raw = original(root, doc)
        directory = out / key
        if args and not directory.exists():
            fresh(directory)
        if (
            directory.resolve() != directory
            or not directory.is_dir()
            or (args and directory.stat().st_mode & 0o077)
        ):
            raise ValueError("Missing or unprotected image directory")
        n = int(doc["pages"])
        records[key] = []
        for start in range(1, n + 1, 3):
            stopped(out)
            paths = {i: directory / f"{i}.json" for i in range(start, min(n + 1, start + 3))}
            needed = [i for i, p in paths.items() if not p.exists()]
            if args and needed:
                for row in rd_isolated.extract(args, raw, n, needed):
                    row.update(sha256=key, engine=proof["image"])
                    publish(paths[row["page"]], counts.encoded(row))
            for path in paths.values():
                value = load(path)
                if args and value["engine"] != proof["image"]:
                    raise ValueError("Reader changed during run")
                records[key].append(value)
        contents(directory, {f"{i}.json" for i in range(1, n + 1)})
    contents(out, set(records))
    # One engine for the whole batch. Old receipts came from the initial
    # inline worker. The target digest covers every other field byte for byte.
    workers = {v["engine"] for rows in records.values() for v in rows}
    if len(workers) != 1 or not workers <= {proof["image"], proof["original"]}:
        raise ValueError("Changed or mixed image workers")
    return counts.image_counts(docs, records, workers.pop())


def replay(mode, root, folder, out, pins, baseline, runtime=None, chinese=None, resume=False):
    if (
        mode not in {"grids", "ocr"}
        or any(p.resolve() != p or not p.is_dir() for p in (root, folder))
        or (not runtime and (resume or chinese))
        or (runtime and (mode == "ocr") != (chinese is not None))
    ):
        raise ValueError("Use canonical inputs and supply the language file only for OCR generation")
    proof = pins["inputs"]
    docs, sample = inputs(folder, proof, baseline)
    args = rd_isolated.command(runtime, proof, chinese) if runtime else None
    with receipts(out, bool(runtime), resume):
        if mode == "grids":
            result = inspect_grids(root, docs, sample, out, proof, args)
        else:
            result = inspect_images(root, docs, out, proof, args)
    if counts.encoded(result) != counts.encoded(pins[mode]):
        raise ValueError("Results differ from the sealed study. Preserve the receipts for review.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["grids", "ocr"])
    for name in ("archive", "report", "receipts"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--runtime", type=Path, help="Write a new reading with a dedicated Linux venv. Default: verify only."
    )
    parser.add_argument("--chinese", type=Path, help="Pinned chi_sim.traineddata for new OCR only")
    parser.add_argument("--resume", action="store_true", help="Continue an incomplete private reading")
    args = parser.parse_args()
    result = replay(
        args.mode,
        args.archive,
        args.report,
        args.receipts,
        json.loads(RD_PAGES.read_bytes()),
        json.loads(RD_COVERAGE.read_bytes()),
        args.runtime,
        args.chinese,
        args.resume,
    )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
