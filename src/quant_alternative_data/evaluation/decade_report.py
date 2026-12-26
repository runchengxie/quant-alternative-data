"""Render the reviewed FY2016–25 snapshot. Keep price diagnostics local."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from ..storage import git_marker

DOCS = Path(__file__).resolve().parents[3]/"docs"


def tables(data, private=False):
    result = []
    for key, target, coverage in [("cash_", "roa_next", "statements"), ("", "sales_next", "history")]:
        panel = data[key+"years"]
        summary = data[key+"summary"]
        rows, prices = [], []
        for r in panel:
            test = r[target] or {}
            rows.append(dict(year=r["year"], annual=r["annual"], inputs=r[coverage], cohort=r["cohort"],
                             archived=r["archived"], n=test.get("comparable"), raw=test.get("raw"),
                             adjusted=test.get("partial"), gain=(r["forward"] or {}).get("improvement")))
            if private:
                for months, field in [(3, "three_month"), (12, "twelve_month")]:
                    if r[field]:
                        prices.append([r["year"], months, r[field]])
        info = summary[target]["partial"]
        table = dict(rows=rows, summary=dict(mean=info["mean"], positive=info["positive"], n=info["n"],
                                             gain=summary["forward"]["mean"], windows=summary["forward"]["n"]))
        if private:
            table["prices"] = prices
        result.append(table)
    return result


def script(data, private=False):
    body = json.dumps(tables(data, private), indent=2, allow_nan=False).replace("<", "\\u003c")
    return "const decadeData = "+body+";\n"


def render(data, output):
    if any(git_marker(p) for p in output.resolve().parents):
        raise ValueError("Private report must be outside Git")
    if script(data) != (DOCS/"decade-data.js").read_text():
        raise ValueError("Recheck commentary before publishing a different snapshot")
    html = (DOCS/"decade.html").read_text()
    # Local reports keep the standalone header and do not load site modules.
    html = html.replace('<script type="module" src="navigation.mjs"></script>', "")
    for name in ("atlas.css", "navigation.css", "decade.css"):
        html = html.replace(f'<link rel="stylesheet" href="{name}">',
                            "<style>"+(DOCS/name).read_text()+"</style>")
    for name in ("theme.js", "decade-data.js", "decade.js"):
        js = script(data, True) if name == "decade-data.js" else (DOCS/name).read_text()
        html = html.replace(f'<script src="{name}"></script>', "<script>"+js+"</script>")
    with output.open("x", encoding="utf-8") as f:
        output.chmod(0o600)
        f.write(html)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    data = json.loads(args.summary.read_bytes())
    if data["source"] != sha256(Path(__file__).with_name("decade.py").read_bytes()).hexdigest():
        raise ValueError("Unmatched study revision")
    render(data, args.html)


if __name__ == "__main__":
    main()
