"""Run a pinned local reader in a Linux namespace without access to project files."""

import json
import subprocess
from pathlib import Path

from .archive_growth import digest


def limits():
    import resource

    resource.setrlimit(resource.RLIMIT_AS, (1536 * 1024**2,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (145,) * 2)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def command(runtime, proof, chinese=None):
    if runtime.resolve(strict=True) != runtime or not (runtime / "bin/python").is_file():
        raise ValueError("Use a trusted, dedicated Linux reader environment")
    reader = Path(__file__).with_name("rd_grid.py" if chinese is None else "rd_ocr.py")
    if reader.resolve() != reader or digest(reader) != proof["grid" if chinese is None else "image"]:
        raise ValueError("Reader has changed")
    args = [
        "bwrap",
        "--unshare-all",
        "--new-session",
        "--die-with-parent",
        "--clearenv",
        "--setenv",
        "PATH",
        "/usr/bin",
        "--setenv",
        "HOME",
        "/tmp",
        "--tmpfs",
        "/tmp",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib",
        "/lib64",
        "--symlink",
        "usr/bin",
        "/bin",
        "--chdir",
        "/tmp",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--setenv",
        "OMP_THREAD_LIMIT",
        "1",
        "--setenv",
        "OPENBLAS_NUM_THREADS",
        "1",
        "--ro-bind",
        str(runtime),
        "/env",
        "--ro-bind",
        str(reader),
        "/worker.py",
    ]
    if chinese is not None:
        if (
            chinese.resolve(strict=True) != chinese
            or digest(chinese) != proof["chinese"]
            or digest(Path("/usr/bin/tesseract")) != proof["tesseract"]
        ):
            raise ValueError("Changed OCR resources")
        args.extend(["--ro-bind", str(chinese), "/model/chi_sim.traineddata"])
    return args + ["/env/bin/python", "-IB", "/worker.py"]


def extract(args, data, count, pages=()):
    child = subprocess.run(
        [*args, str(count), *map(str, pages)],
        input=data,
        capture_output=True,
        timeout=174 if pages else 170,
        preexec_fn=limits,
        check=False,
    )
    if child.returncode or len(child.stdout) > 2 * 1024**2:
        raise RuntimeError("Reader failed, check the restricted runtime before resuming")
    results = json.loads(child.stdout)
    if [r["page"] for r in results] != list(pages or range(1, count + 1)):
        raise ValueError("Missing or reordered pages")
    return results
