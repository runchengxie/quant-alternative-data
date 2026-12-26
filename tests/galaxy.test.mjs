import test from 'node:test';
import assert from 'node:assert/strict';
import {nodes, active, adjacent, reports, evidence} from '../docs/galaxy-model.mjs';
import {Euler, Vector3} from '../docs/vendor/three-math.js';

test('Each edge has a named issuer, year and source page', () => {
  const ids=new Set(nodes.map(n=>n.id));
  assert.equal(ids.size,21);
  for (const lang of ["en","zh"]) assert.equal(new Set(nodes.map(n=>n[lang])).size,21);
  assert.equal(reports.length,14);
  assert.equal(evidence.length,71);
  assert.equal(new Set(reports.map(r=>r.sha)).size,14);
  for (const r of reports) {
    assert.ok(Number.isFinite(Date.parse(r.received)));
    assert.match(r.sha,/^[a-f0-9]{64}$/);
    assert.match(r.url,/^https:\/\/static\.cninfo\.com\.cn\/finalpage\/\d{4}-\d{2}-\d{2}\/\d+\.PDF$/);
    assert.ok(Number.isInteger(r.page) && r.page>0);
  }
  for (const year of [0,2022,2023,2024,2025]) {
    const edges=active(year);
    assert.equal(new Set(edges.map(([a,b])=>a+'>'+b)).size,edges.length);
    for (const [a,b,refs] of edges) {
      assert.ok(ids.has(a) && ids.has(b) && a!==b);
      assert.ok(refs.every(r=>(!year || r.year===year) && [a,b].includes(r.code)));
      assert.ok(adjacent(a,year).some(link=>link.id===b && !link.upstream));
      assert.ok(adjacent(b,year).some(link=>link.id===a && link.upstream));
    }
  }
});

test('Only explicitly reported years and supply directions appear', () => {
  assert.deepEqual([0,2022,2023,2024,2025].map(year=>active(year).length),[24,23,23,24,1]);
  assert.deepEqual(active(2025)[0].slice(0,2),['300666','tsmc']);
  assert.ok(adjacent('688213',2024).every(link=>link.upstream));
  assert.equal(adjacent('688082',2025).length,0);
  assert.ok(!nodes.some(n=>n.id==='688120'));
});

test('The local Three.js build rotates across the depth axis', () => {
  const p=new Vector3(1,0,0).applyEuler(new Euler(0,Math.PI/2,0,'YXZ'));
  assert.ok(Math.abs(p.z+1)<1e-10);
});
