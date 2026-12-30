"""What prevented a comparison for 335 US pairs? Offline, original matches held fixed."""
import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
from zipfile import BadZipFile

from ..paths import PROFIT_PAIRS, SEC_CASH_FINGERPRINTS, US_PAIR_GAPS
from ..storage import outside
from . import pair_filings, profit_inputs, profit_pairs as pairs
from .audit_values import signature, verify

FIELDS = ("year","may","august","reasons","late","known","unresolved","absent")


def notices(rows):
    flags = list(rows)
    return [len(flags)] + [sum(f & mask == mask for f in flags) for mask in (1,2,3,4,8,16)]


def annual(year, fixed, expected, details):
    may, august = [0]*6, [0]*6
    reasons, late = Counter(), Counter()
    known, missing, absent, lines = [], [], [], []
    for a,b in fixed:
        left, right = details[a,year+1], details[b,year+1]
        for code,side in ((a,left),(b,right)):
            why = side.may.reason
            if expected[code].future != side.may.ratio:
                raise ValueError("Changed original target")
            if why == "outside_window":
                late[side.august.reason] += 1
            elif side.august != side.may:
                raise ValueError("Unexpected target replacement")
            reasons[why] += 1
            (known if why == "known" else missing).append(side.flags)
            if why == "missing":
                absent.append(side.flags)
        first = pairs.state(left.may.ratio, right.may.ratio)
        last = pairs.state(left.august.ratio, right.august.ratio)
        may[first] += 1
        august[last] += 1
        lines.append(f"{year}|{left.line(a)}|{right.line(b)}|{first}|{last}")
    def ordered(counter):
        if counter.keys() - set(pair_filings.REASONS):
            raise ValueError("Unknown reason")
        return [counter[k] for k in pair_filings.REASONS]
    return dict(year=year,may=may,august=august,reasons=ordered(reasons),late=ordered(late),
                known=notices(known),unresolved=notices(missing),absent=notices(absent),ledger=signature(lines))


def release(series, audit, baseline):
    verify(series, audit)
    verify(baseline, [entry["may"] for entry in series])
    return [{k:entry[k] for k in FIELDS} for entry in series]


def examine(panel, index, statements, folder, audit, stop):
    if stop.exists():
        raise InterruptedError("Stop requested")
    if version("edgartools") != "6.7.0":
        raise ValueError("Requires the reviewed EdgarTools version")
    pins = json.loads(SEC_CASH_FINGERPRINTS.read_bytes())
    sealed = json.loads(PROFIT_PAIRS.read_bytes())
    saved = json.loads(US_PAIR_GAPS.read_bytes())
    book = pairs.read(profit_inputs.frozen(outside(panel),sealed["panel"]))
    grouped = {y:list(pairs.main_pairs(book["US",y])) for y in pairs.YEARS}
    targets = {(c,y+1) for y,group in grouped.items() for p in group for c in p}
    if len(targets) != sum(len(g)*2 for g in grouped.values()) or len(targets) != 3236:
        raise ValueError("Changed or repeated member")
    members = pair_filings.observations(outside(index),outside(statements),outside(folder),targets,pins,stop)
    rows = [annual(y,group,book["US",y],members) for y,group in grouped.items()]
    return release(rows,json.loads(outside(audit).read_bytes()),saved["may"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panel",type=Path,help="Sealed private profit-ranks CSV")
    p.add_argument("index",type=Path,help="SEC cash study original index.csv")
    p.add_argument("statements",type=Path,help="Sealed SEC panel.csv")
    p.add_argument("folder",type=Path,help="Retained submissions and Companyfacts ZIPs with receipts")
    p.add_argument("audit",type=Path,help="Private Java us-pair-gaps output")
    p.add_argument("stop",type=Path,help="Stop if this file exists")
    args = p.parse_args()
    try:
        report = examine(**vars(args))
    except (ImportError, ValueError, KeyError, OSError, ArithmeticError, BadZipFile) as ex:
        p.error("Check the local archives, reader version, audit and stop flag ("+type(ex).__name__+")")
    print(json.dumps(report,allow_nan=False,separators=(",",":")))


if __name__ == "__main__":
    main()
