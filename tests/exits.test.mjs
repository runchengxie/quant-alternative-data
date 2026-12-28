import {notices, lookup, matches, noticeLink} from '../docs/notice-model.mjs';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {dates,horizons,select} from '../docs/exit-model.mjs';
import {findTopics} from '../docs/library.mjs';

test('The private study export contains only aggregate counts and scheduled dates',()=>{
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

test('The public index separates a new trading venue from exchange and cash terms',()=>{
  assert.equal(notices.length,select(null,null).causes[2]);
  assert.equal(new Set(notices.map(x=>x.symbol)).size,61);
  assert.equal(matches('', 'registration').length,49);
  assert.equal(matches('', 'transfer_notice').length,6);
  assert.equal(matches('', 'board_record').length,0);
  assert.equal(lookup('400099').announced_start,'20211208');
  assert.equal(lookup('600687').announced_start,'20210830');
  assert.equal(lookup('600242').announced_start,'20230818');
  assert.equal(lookup('400191').announced_start,'20230908');
  assert.equal(matches('', 'exchange').length,5);
  assert.equal(matches('', 'election').length,1);
  for(const r of notices) {
    assert.ok(r.source.startsWith('https://'));
    assert.ok(!('target' in r || 'side' in r || 'proceeds' in r));
    assert.equal(!!r.successor,r.form==='exchange');
    assert.equal(!!r.cash_option_cny,r.form==='election');
    assert.equal(!!r.board_code,!r.successor&&!r.cash_option_cny);
    assert.deepEqual(lookup(r.symbol),r);
    if(r.board_code) assert.equal(lookup(r.board_code),r);
  }
});

test('Date disagreement and planned transfers stay visible under the old code',()=>{
  assert.equal(lookup('600240').alternate_delisted,'20200206');
  assert.equal(lookup('600240').delisted,'20200205');
  assert.equal(lookup('400078').announced_start,'20200619');
  assert.equal(lookup('600213').cash_option_cny,'6.42');
  assert.equal(lookup('600270').shares_per_old,'3.8225');
  assert.equal(lookup('600150'),undefined);
  assert.equal(lookup('bogus'),undefined);
  assert.deepEqual(matches('２０２４ 泛海'),[lookup('000046')]);
  assert.deepEqual(matches('000046','exchange'),[]);
  assert.deepEqual(matches('400205'),[lookup('000046')]);
  assert.deepEqual(matches('601598'),[lookup('600270')]);
  for(const lang of ['en','zh']) {
    for(const q of ['000046','400205','泛海控股']) {
      assert.equal(findTopics(q,lang)[0].href,'exits.html?notice=000046#'+lang);
    }
    assert.equal(noticeLink(lookup('400078'),lang),'exits.html?notice=600747#'+lang);
  }
});
