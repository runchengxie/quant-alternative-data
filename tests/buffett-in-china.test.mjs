import test from 'node:test';
import assert from 'node:assert/strict';
import {capacity,tender} from '../docs/buffett-model.mjs';
import {cases} from '../docs/buffett-cases.mjs';
import {topic} from '../docs/library.mjs';

test('Position, minority ownership and whole trading days',()=>{
  assert.equal(capacity(10).position,700000);
  assert.equal(capacity(10).stake.toFixed(2),"0.07");
  assert.equal(capacity(10).days,7);
  assert.equal(capacity(1).days,1);
  assert.equal(capacity(100).days,70);
});
test('Unaccepted shares are exposed to the residual price',()=>{
  assert.equal(tender(0,-20),-20);
  assert.equal(tender(100,-20),16.58);
  assert.equal(tender(10,-5).toFixed(2),'-2.84');
});
test('Paired notes and dated filing links',()=>{
  assert.equal(new Set(cases.map(c=>c.code)).size,27);
  assert.deepEqual([...new Set(cases.map(c=>c.group))].sort(),[1,2,3,4,5]);
  for(const lang of ['en','zh']){
    assert.equal(topic('buffettChina',lang).href,'buffett-in-china.html#'+lang);
    for(const c of cases) {
      assert.ok(c[lang].length>20);
      assert.equal(c.sources.length,3);
      if(c.cash!=='—') assert.ok(c.sources[0]);
      for(const [date,url] of c.sources.filter(Boolean)) {
        assert.equal(new URL(url).searchParams.get('stockid'),c.code);
        assert.ok(date<'2027-01-01');
      }
    }
  }
});

import {priorities,readings} from '../docs/buffett-principles.mjs';

test('The original weights describe research priorities and the readings identify sources',()=>{
  assert.deepEqual(priorities.map(row=>row[0]),[20,15,15,10,15,15,5,5]);
  for(const [, ...labels] of priorities) {
    assert.equal(labels.length,4);
    assert.ok(labels.every(Boolean));
  }
  assert.equal(readings.length,5);
  for(const item of readings){
    for(const lang of ['en','zh']){
      assert.ok(item[lang][0].endsWith(lang==='en'?'?':'？'));
      assert.ok(item[lang][1].length>40);
    }
    assert.ok(item.links.length);
    for(const [label,url] of item.links){
      assert.ok(label);
      assert.equal(new URL(url).protocol,'https:');
    }
  }
});
