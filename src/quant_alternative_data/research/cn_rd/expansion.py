"""Plan additional A-share collection without changing the frozen CN1 experiment."""
import argparse
import csv
import json

from ...paths import ROOT
from .holdout import frozen_sample, load_protocol
from ...universe.sampling import draw_plan


def plan():
    protocol = load_protocol()
    prior = set(protocol["development_issuers"] + list(protocol["exposed_issuers"]))
    holdout = set(frozen_sample(protocol))
    sector = protocol["universe"]["industry_code"]
    frame = []
    with (ROOT / protocol["universe"]["file"]).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            code = row["code"]
            if row["industry_code"] != sector or not code.startswith(tuple(protocol["code_prefixes"])):
                continue
            role = "holdout" if code in holdout else "development" if code in prior else "candidate"
            candidate = dict(market="CN", security_id=code, issuer_id="CN:" + code,
                             sector=sector, role="candidate")
            frame.append(candidate)
            if role != "candidate":
                frame.append(dict(candidate, role=role))
    result = draw_plan(frame, {("CN", sector): 30}, "cn-expansion-v1")
    result["fiscal_years"] = protocol["fiscal_years"]
    return result


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(plan(), indent=2))
