"""Check local sources offline. Only fetch missing development PDFs on request."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import tomllib
import urllib.request
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from ..paths import DEVELOPMENT_INDEX as INDEX
from ..storage import git_marker


@dataclass(frozen=True)
class Source:
    path: Path
    sha256: str
    url: str = ""


@dataclass(frozen=True)
class Paths:
    project: Path
    development: Path
    batch: Path
    manifest: Path


def child(root, value):
    path = Path(value)
    resolved = (root / path).resolve()
    if not value or path.anchor or ".." in path.parts or not resolved.is_relative_to(root.resolve()):
        raise ValueError(f"Invalid relative path: {value}")
    return resolved


PROJECT_IDS = ("quant-alternative-data", "quant-fundamental-research")
PROJECTS = frozenset(
    value for name in PROJECT_IDS for value in (name, f"quant/{name}")
)


def default_config(config_root):
    new = config_root / "projects/quant-fundamental-research/archive.toml"
    try:
        new.lstat()
    except FileNotFoundError:
        old = config_root / "projects/quant-alternative-data/archive.toml"
        if old.is_file():
            return old
    return new


def load_paths(data_root, config):
    settings = tomllib.loads(config.read_text(encoding="utf-8-sig"))
    project = settings["project"]
    if project not in PROJECTS:
        raise ValueError("Unexpected project")
    if "project_root" in settings:
        value = settings["project_root"]
        if not isinstance(value, str) or not Path(value).is_absolute():
            raise ValueError("project_root must be an absolute path")
        root = Path(value)
        if (root.name not in PROJECT_IDS or not root.is_dir()
                or root.resolve() != root or any(git_marker(p) for p in (root, *root.parents))):
            raise ValueError("Expected an existing canonical project_root outside Git")
    else:
        root = child(data_root, project)
    batch = child(root, settings.get("batch", "."))
    return Paths(root, child(root, settings["development"]), batch,
                 child(batch, settings.get("manifest", "verified-sources.json")))


def validate(sources):
    if not sources or len({s.path for s in sources}) != len(sources):
        raise ValueError("Empty or duplicate source list")
    if any(not re.fullmatch("[a-f0-9]{64}", s.sha256) for s in sources):
        raise ValueError("Invalid SHA-256")
    return sources


def manifest_sources(batch, manifest):
    rows = json.loads(manifest.read_text(encoding="utf-8-sig"))["files"]
    return validate([Source(child(batch, r["path"]), r["sha256"]) for r in rows])


def inventory(directory):
    with INDEX.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return validate([Source(directory / r["url"].split("/")[-1].lower(),
                            r["sha256"], r["url"]) for r in rows])


def check(source):
    if source.path.is_symlink():
        return "mismatch"
    if not source.path.exists():
        return "missing"
    with source.path.open("rb") as f:
        return "ok" if hashlib.file_digest(f, "sha256").hexdigest() == source.sha256 else "mismatch"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected redirect")


def request(url, offset):
    headers = {"Range": f"bytes={offset}-"} if offset else {}
    return urllib.request.build_opener(NoRedirect).open(
        urllib.request.Request(url, headers=headers), timeout=45)


def fetch(source):
    state = check(source)
    if state == "ok":
        return
    if state != "missing" or not re.fullmatch(
            r"https://static\.cninfo\.com\.cn/finalpage/\d{4}-\d\d-\d\d/\d+\.PDF", source.url):
        raise ValueError(f"Refusing download: {source.path.name}")
    source.path.parent.mkdir(parents=True, exist_ok=True)
    part = source.path.with_suffix(".pdf.part")
    if part.is_symlink() or (part.exists() and part.stat().st_nlink != 1):
        raise ValueError("Unsafe partial file")
    candidate = Source(part, source.sha256)
    if check(candidate) != "ok":
        offset = part.stat().st_size if part.exists() else 0
        with request(source.url, offset) as response:
            if response.status == 206:
                m = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
                if not m or int(m[1]) != offset or int(m[2]) < offset or int(m[2])+1 != int(m[3]):
                    raise ValueError("Unexpected range")
            elif response.status != 200:
                raise ValueError("Unexpected status")
            with part.open("ab" if response.status == 206 else "wb") as out:
                shutil.copyfileobj(response, out)
        if check(candidate) != "ok":
            part.rename(part.with_name(part.name + "." + os.urandom(8).hex() + ".rejected"))
            raise ValueError("SHA-256 mismatch")
    os.link(part, source.path)
    part.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["path", "plan", "verify", "fetch"])
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--set", choices=["all", "development", "batch"])
    args = parser.parse_args()
    try:
        roots = {}
        workspace = args.workspace
        if not workspace and os.getenv("CONFIG_ROOT"):
            workspace = Path(os.environ["CONFIG_ROOT"]) / "shared/workspace.toml"
        if workspace:
            roots = tomllib.loads(workspace.read_text(encoding="utf-8-sig"))["roots"]
        data = Path(os.getenv("DATA_ROOT") or roots["DATA_ROOT"])
        config = args.config or default_config(
            Path(os.getenv("CONFIG_ROOT") or roots["CONFIG_ROOT"]))
        if not data.is_absolute() or not config.is_absolute():
            raise ValueError("Provide absolute roots and config")
        paths = load_paths(data, config)
        if args.action == "path":
            print(paths.project)
            return 0
        group = args.set or ("development" if args.action == "fetch" else "all")
        if args.action == "fetch" and group != "development":
            parser.error("Only development PDFs can be fetched")
        groups = {}
        if group != "batch":
            groups["development"] = inventory(paths.development)
        if group != "development":
            groups["batch"] = manifest_sources(paths.batch, paths.manifest)
        failed = False
        for label, sources in groups.items():
            counts = Counter()
            for source in sources:
                if args.action == "fetch":
                    fetch(source)
                state = check(source)
                counts[state] += 1
                if state != "ok":
                    print(label, state, source.path.name)
                    failed = True
            print(label, dict(counts))
        return int(failed and args.action != "plan")
    except (KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
