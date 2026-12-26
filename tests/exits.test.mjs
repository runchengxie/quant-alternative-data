import assert from 'node:assert/strict';
import {test} from 'node:test';
import {dates,horizons,select} from '../docs/exit-model.mjs';
import {findTopics} from '../docs/library.mjs';

test('Only aggregate counts and scheduled dates appear on Pages',()=>{
  assert.equal(dates.length,9);
  assert.deepEqual(horizons,[1,5,20,60,120,252]);
  for(const row of dates){
    assert.equal(row.length,10);
    assert.ok(row.every(x=>Number.isSafeInteger(x)&&x>=0));
    assert.match(String(row[0]),/^20(1[89]|2[0-6])06\d{2}$/);
    const {causes,series}=select(row[0],20);
    assert.equal(causes.length,3);
    assert.deepEqual(series,series.toSorted((a,b)=>a-b));
    assert.ok(series.at(-1)<=causes[0]+causes[1]);
  }
});

test('The same security and target enter the sample once',()=>{
  const all=select(null,null);
  assert.deepEqual(all.causes,[112,3,61]);
  assert.equal(all.total,176);
  assert.equal(all.found,63);
  assert.deepEqual(all.series,[11,37,63,88,102,106]);
  assert.deepEqual(select('bad','-1'),all);
  assert.equal(select('20180601','20').found,19);
  assert.equal(select('20180601',252).found,51);
  assert.deepEqual(select(20190603,1).causes,[1,3,1]);
  assert.deepEqual(select(20250603,120).causes,[11,0,26]);
  assert.equal(select(20260601,60).found,7);
});

test('Search opens the localized evidence explorer',()=>{
  for(const lang of ['en','zh']){
    for(const query of ['delisting','退市','停牌']){
      assert.equal(findTopics(query,lang)[0].href,'exits.html#'+lang);
    }
  }
});
