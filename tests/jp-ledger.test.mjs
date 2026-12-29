import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {japan} from '../docs/jp-evidence.mjs';
import {clockModes,deadline,sum,sync,view,years,yearRows,scale} from '../docs/jp-model.mjs';
import {copy} from '../docs/jp-copy.mjs';
import {topic,findTopics} from '../docs/library.mjs';

test('Japanese daily, document, period and issuer counts reconcile without individual data',()=>{
  const {totals,calendar,fiscal,pilot,links}=japan;
  const bytes=readFileSync(new URL('../docs/jp-evidence.mjs',import.meta.url),'utf8');
  assert.doesNotMatch(bytes,/https?|sha256|[0-9a-f]{40}|S[0-9A-Z]{7}|E\d{5}/);
  for(const row of [totals,pilot,links,...calendar,...fiscal])
    assert.ok(Object.values(row).every(n=>Number.isSafeInteger(n)&&n>=0));
  assert.deepEqual(calendar.map(r=>r.year),Array.from({length:11},(_,i)=>2016+i));
  assert.deepEqual(fiscal.map(r=>r.year),[2016,...years]);
  assert.equal(totals.days,3652);
  for(const k of Object.keys(calendar[0]).filter(k=>k!=='year'))assert.equal(sum(calendar,k),totals[k],k);
  for(const k of ['periods','eligible'])assert.equal(sum(fiscal,k),totals[k],k);
  assert.equal(sum(fiscal,'issuers'),totals.issuer_years);
  assert.ok(totals.issuer_years<=totals.periods&&totals.periods<=totals.eligible);
  assert.ok(totals.issuers<=totals.directory&&totals.ten<=totals.issuers);
  assert.equal(totals.corrections+links.repeats,totals.amendments);
  assert.equal(links.issuer+links.ambiguous+links.unresolved+links.earlier+links.matched,totals.corrections);
  assert.ok(links.affected<=links.matched&&links.code_change<=links.matched);
  assert.equal(pilot.pairs,99);
  assert.equal(pilot.issuers,pilot.pairs);
  assert.deepEqual([pilot.consolidated,pilot.standalone,pilot.ifrs,pilot.us],[79,18,1,1]);
  assert.equal(pilot.domestic+pilot.ifrs+pilot.us,pilot.pairs);
  assert.equal(pilot.domestic,pilot.complete);
  assert.equal(pilot.facts,3*pilot.complete);
});

test('The completed window keeps calendar rows, company dates and years separate',()=>{
  const {totals:t,links,fiscal}=japan;
  assert.deepEqual([t.records,t.originals,t.documents,t.amendments,t.corrections],
    [891912,75510,75460,7100,7099]);
  assert.deepEqual([links.matched,links.affected,links.ambiguous,links.code_change],[7097,6208,2,28]);
  assert.deepEqual([t.directory,t.eligible,t.issuers,t.periods,t.issuer_years,t.ten],
    [3812,30694,3730,30694,30625,395]);
  assert.deepEqual(['standard','day90','month3','day_only','month_only','followed','changed365']
    .map(k=>sum(fiscal,k)),[30464,27581,29692,126,2237,29801,3110]);
  assert.deepEqual(['march','march_only','pre_open','pre_close','after']
    .map(k=>sum(yearRows,k)),[18265,1279,0,1031,248]);
  assert.equal(sum(fiscal,'standard')-sum(fiscal,'followed'),663);
  assert.equal(sum(fiscal,'eligible')-sum(fiscal,'unique'),2*sum(fiscal,'multiple')+sum(fiscal,'repeated'));
  assert.equal(deadline({year:2025,clock:'close'}).late,35);
});

test('Annual endpoints, missing follow-up and two submission clocks',()=>{
  assert.deepEqual(years,[2017,2018,2019,2020,2021,2022,2023,2024,2025]);
  for(const r of japan.fiscal){
    assert.equal(r.month3-r.day90,r.month_only-r.day_only);
    assert.equal(r.march_only,r.march3-r.march90);
    assert.equal(r.march_only,r.pre_open+r.pre_close+r.after+r.weekend);
    assert.equal(r.pre_open+r.weekend,0);
    assert.ok(r.day90+r.month_only<=r.standard&&r.march3<=r.march);
    assert.ok(r.march_only<=scale&&r.march<=r.standard&&r.standard<=r.unique&&r.unique<=r.issuers);
    assert.ok(r.followed<=r.standard&&r.changed365<=r.followed&&r.changed365<=r.affected);
    assert.ok(r.affected<=r.standard&&r.multiple+r.issuers<=r.eligible);
  }
  for(const r of yearRows){
    const open=deadline({year:r.year,clock:'open'}),close=deadline({year:r.year,clock:'close'});
    if(open.weekend){
      assert.equal(open.late,null);
      assert.equal(close.late,null);
      assert.equal(r.march_only,0);
    }else{
      assert.equal(open.late,r.march_only);
      assert.equal(close.late+close.earlier,r.march_only);
      assert.equal(open.late-close.late,r.pre_close);
    }
  }
  assert.equal(deadline({year:2023,clock:'open'}).late,283);
  assert.equal(deadline({year:2023,clock:'close'}).late,54);
  assert.equal(deadline({year:2023,clock:'close'}).time,'15:00');
  assert.equal(deadline({year:2025,clock:'close'}).time,'15:30');
  assert.ok(sum(japan.fiscal,'month_only')>0&&sum(japan.fiscal,'day_only')>0);
});

test('Deep links preserve supported dates and both language catalogs',()=>{
  assert.deepEqual(view(new URLSearchParams('year=2016&clock=extra')),{year:2023,clock:'open'});
  for(const year of years)for(const clock of clockModes){
    const query=new URLSearchParams('source=index');
    sync(query,{year,clock});
    assert.equal(query.get('source'),'index');
    assert.deepEqual(view(query),{year,clock});
  }
  for(const lang of ['en','zh']){
    assert.ok(copy[lang].title);
    assert.equal(topic('japan',lang).href,'jp-ledger.html#'+lang);
    assert.ok(topic('japanMethods',lang).href.endsWith(lang==='zh'?'jp-ledger.zh-CN.md':'jp-ledger.md'));
    assert.ok(findTopics('EDINET',lang).some(t=>t.href===topic('japan',lang).href));
  }
});
