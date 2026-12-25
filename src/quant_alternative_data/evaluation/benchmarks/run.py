"""Linux only. Stream hash-checked PDFs into isolated reader processes."""
import csv
import hashlib
import json
from pathlib import Path
import os
import subprocess
import sys
import select



def worker(tool):
    command = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session",
               "--clearenv", "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin",
               "--setenv", "OPENBLAS_NUM_THREADS", "1", "--setenv", "OMP_NUM_THREADS", "1",
               "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--chdir", "/tmp",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
               "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin"]
    paths = ["env", "reader.py", "local_rules.py"]
    extra = {"statements":"moqian-fin-lens/src", "moqian":"moqian-fin-lens/src", "ashare":"a-share-financials"}.get(tool)
    if extra:
        paths.append(extra)
        command.extend(["--setenv", "PYTHONPATH", "/"+extra])
    for name in paths:
        command.extend(["--ro-bind", str(Path.cwd()/name), "/"+name])
    return subprocess.Popen(command+["/env/bin/python", "-B", "/reader.py", tool],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def sample(source):
    from src.quant_alternative_data.research.cn_rd.holdout import frozen_sample, load_protocol
    excluded = set(frozen_sample(load_protocol()))
    with (source/"registry.csv").open() as f:
        rows = list(csv.DictReader(f))
    scans = [json.loads(s) for s in (source/"extended.jsonl").read_text().splitlines()]
    if len(rows) != 1900 or len({r["sha256"] for r in rows}) != len(rows):
        raise ValueError("Expected 1900 distinct originals")
    for r, scan in zip(rows, scans, strict=True):
        if r["code"] in excluded or any(scan[k] != r[k] for k in ("code","year","sha256","url")):
            raise ValueError("Invalid snapshot")
        r["group"] = scan["status"]
    rows.sort(key=lambda r: r["sha256"])
    eligible = [r for r in rows if r["group"] != "multiple_files"]
    fixed = [r for r in eligible if r["code"] in ("002249","300503") and r["year"] in ("2021","2022")]
    rest = [r for r in eligible if r not in fixed]
    for status in ("candidate", "needs_review"):
        fixed.extend([r for r in rest if r["group"] == status][:18])
    if len(fixed) != 40 or len(eligible) != 1894:
        raise ValueError("Unexpected snapshot strata")
    return fixed + [r for r in rest if r not in fixed]


def run(tool, start, end, out):
    root = Path(os.environ["H"]).resolve()
    rows = sample(Path(os.environ["Q"]))[start:end]
    proc = None
    try:
        for r in rows:
            path = (root/r["path"]).resolve()
            if not path.is_relative_to(root):
                raise ValueError("Archive escape")
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != r["sha256"]:
                raise ValueError("Hash mismatch")
            if proc is None:
                proc = worker(tool)
            try:
                proc.stdin.write(f'{r["year"]} {len(raw)}\n'.encode()+raw)
                proc.stdin.flush()
                if not select.select([proc.stdout], [], [], 95)[0]:
                    raise TimeoutError
                result = json.loads(proc.stdout.readline())
            except (TimeoutError, BrokenPipeError, json.JSONDecodeError) as e:
                proc.kill()
                proc.wait()
                proc = None
                result = dict(error=type(e).__name__)
            print(json.dumps(dict(result, sha256=r["sha256"], tool=tool)), file=out, flush=True)
    finally:
        if proc:
            proc.stdin.close()
            proc.wait(timeout=15)


if __name__ == "__main__":
    with open(sys.argv[4], "x") as out:
        run(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), out)
