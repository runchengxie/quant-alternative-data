"""Compare a reviewed input manifest independently of the replay cutoff."""

from hashlib import sha256
import json
from pathlib import Path

from ..processing.desk import read_json


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(data.encode("utf-8")).hexdigest()


def check_inputs(market, expected, start, opens, lock, **source):
    # Freeze membership as a set, but preserve every ordered session, even
    # those after the current cutoff. Do not store individual IDs or sources.
    manifest = dict(
        schema="replay-inputs.v1",
        market=market,
        expected_count=len(expected),
        expected_sha256=digest(sorted(expected)),
        calendar_start=start.isoformat(),
        open_count=len(opens),
        opens_sha256=digest([op.isoformat() for op in opens]),
        **source,
    )
    # In Python True == 1 == 1.0. Compare the typed JSON representations.
    if lock is not None and digest(lock) != digest(manifest):
        raise ValueError("input lock mismatch")
    return dict(input_lock=manifest, lock_verified=lock is not None)


def lock_options(parser):
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--freeze", action="store_true",
                      help="print only the input manifest to retain separately")
    mode.add_argument("--lock", type=Path, help="require this saved manifest to match")


def read_lock(path):
    if path is None:
        return None
    lock = read_json(path)
    if not isinstance(lock, dict):
        raise ValueError("invalid input lock")
    return lock
