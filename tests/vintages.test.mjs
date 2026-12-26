import {test} from 'node:test';
import assert from 'node:assert/strict';
import {years} from '../docs/vintage-data.mjs';
import {findTopics} from '../docs/library.mjs';

test('The source comparison uses 185 common identities, distinct from the 186 SEC firms',()=>{
  assert.deepEqual(years.map(r=>r[0]),Array.from({length:10},(_,i)=>2015+i));
  for(const [fy,latest,published,bounded,sec,formed,cash] of years) {
    assert.ok(sec<=cash && cash<=formed && formed<=186);
    assert.ok(cash-sec<=1);
    if (fy===2024) assert.deepEqual([latest,published,bounded],[null,null,null]);
    else assert.ok(latest<=185 && published<=latest && bounded===0);
  }
  assert.deepEqual(years[5].slice(0,7),[2020,160,159,0,114,126,115]);
  assert.ok(years.flat().every(x=>x===null||Number.isFinite(x)));
});

test('All annual estimates reproduce the published totals and signs',()=>{
  for(const [start,pairs,windows,positive,mean] of [[6,1006,10,10,0.246],[9,602,8,0,-0.101]]) {
    const measured=years.filter(row=>row[start+2]!=null);
    assert.equal(measured.length,windows);
    assert.equal(measured.reduce((n,row)=>n+row[start],0),pairs);
    assert.equal(measured.filter(row=>row[start+2]>0).length,positive);
    assert.equal(Number((measured.reduce((s,row)=>s+row[start+2],0)/windows).toFixed(3)),mean);
    for (const row of years) assert.equal(row[start+1]==null,row[start+2]==null);
  }
  assert.equal(years.filter(r=>r[7]<0).length,9);
});

test('Search finds the interactive SEC comparison in both languages',()=>{
  for (const lang of ['zh','en']) {
    assert.equal(findTopics('EdgarTools',lang)[0].href,'vintages.html#'+lang);
    assert.equal(findTopics('美股年报版本',lang)[0].key,'vintage');
  }
});
