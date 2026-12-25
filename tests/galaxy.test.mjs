import test from 'node:test';
import assert from 'node:assert/strict';
import {nodes, active, adjacent} from '../docs/galaxy-model.mjs';
import {Euler, Vector3} from '../docs/vendor/three-math.js';

test('Every mock contract points between two different fictional firms', () => {
  const ids=new Set(nodes.map(n=>n.id));
  assert.equal(ids.size,24);
  for (const time of [0,1,2]) {
    const edges=active(time);
    assert.equal(new Set(edges.map(([a,b])=>a+b)).size,edges.length);
    for (const [a,b] of edges) {
      assert.ok(ids.has(a) && ids.has(b) && a!==b);
      assert.ok(adjacent(a,time).some(link=>link.id===b && !link.upstream));
      assert.ok(adjacent(b,time).some(link=>link.id===a && link.upstream));
    }
  }
});

test('New and expired contracts respect the selected period', () => {
  assert.deepEqual([0,1,2].map(t=>adjacent('F4',t).length),[0,1,1]);
  assert.deepEqual([0,1,2].map(t=>adjacent('F5',t).length),[1,1,0]);
  assert.deepEqual([0,1,2].map(t=>adjacent('F0',t).length),[7,8,7]);
});

test('The local Three.js build rotates across the depth axis', () => {
  const p=new Vector3(1,0,0).applyEuler(new Euler(0,Math.PI/2,0,'YXZ'));
  assert.ok(Math.abs(p.z+1)<1e-10);
});
