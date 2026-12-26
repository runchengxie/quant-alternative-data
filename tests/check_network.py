"""Optional NetworkX cross-check of report rows against the Pages projection."""
import json
import subprocess
from pathlib import Path

import networkx as nx

EXPORT = """
import * as chips from './docs/galaxy-model.mjs';
import {network,sectors} from './docs/sector-reports.mjs';
import {historyRows} from './docs/sector-history.mjs';
const inputs=[{id:'chips',rows:chips.reports},...sectors];
console.log(JSON.stringify(inputs.map(({id,rows},i)=>{
  const view=i?network(sectors[i-1]):chips;
  const raw=rows.concat(historyRows.filter(r=>rows.some(s=>s.code===r.code)));
  const years=[0,2020,2021,2022,2023,2024,2025].map(y=>[y,view.active(y)]);
  return {id,raw,years};
})));
"""


def check():
    data = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e', EXPORT],
        cwd=Path(__file__).resolve().parents[1],
    ))
    totals = {}
    originals = set()
    for theme in data:
        graph = nx.MultiDiGraph()
        for row in theme['raw']:
            if row['sha'] in originals:
                raise ValueError("Repeated annual report")
            originals.add(row['sha'])
            issuer = row['code']
            customers = row.get('names', row.get('customers', []))
            for name in customers:
                if theme['id'] != 'chips':
                    name = theme['id'] + '-' + (name[0] if isinstance(name, list) else name)
                graph.add_edge(issuer, name, year=row['year'], sha=row['sha'])
            for supplier in row.get('suppliers', []):
                graph.add_edge(supplier, issuer, year=row['year'], sha=row['sha'])
        for year, links in theme['years']:
            expected = sorted((a, b, d['sha']) for a, b, d in graph.edges(data=True)
                              if not year or d['year'] == year)
            actual = sorted((a, b, r['sha']) for a, b, refs in links for r in refs)
            pairs = {(a, b) for a, b, _ in expected}
            if expected != actual or len(pairs) != len(links):
                raise ValueError((theme['id'], year))
            counts = totals.setdefault(year, [0, 0])
            counts[0] += len(pairs)
            counts[1] += len(expected)
    annual = [totals.get(yr) for yr in range(2020, 2026)]
    if (len(originals) != 75 or totals.get(0) != [115, 458]
            or annual != [[n, n] for n in [58, 69, 96, 95, 106, 34]]):
        raise ValueError(('Annual sample changed', len(originals), totals))
    print('Reports with links:', len(originals), 'Year: [directed pairs, citations]', totals)


if __name__ == '__main__':
    check()
