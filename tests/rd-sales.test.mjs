import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {markets,format,salesLink} from '../docs/growth-model.mjs';
import {results} from '../docs/rd-results.mjs';
import {salesReview} from '../docs/sales-results.mjs';
import {bases,chartScale,forecastRows,modelComparison,readings,records,salesState,select} from '../docs/sales-model.mjs';
import {copy} from '../docs/sales-copy.mjs';
import {findTopics} from '../docs/library.mjs';

test('Use identical issuers and years for both R&D calculations and the sales control',()=>{
  assert.deepEqual(Object.keys(salesReview),markets);
  for(const market of markets) {
    const source=results[market], rows=records(market);
    assert.deepEqual(rows.map(r=>r.year),[2020,2021,2022,2023,2024,null]);
    for(const [i,row] of rows.entries()) {
      const earlier=source.annual[i]??source.summary;
      for(const k of ['formed','n','current','own']) assert.ok(Math.abs(row[k]-earlier[k])<1e-12,k);
      if(row.year) {
        assert.equal(earlier.groups.size,row.size);
        assert.equal(row.ps_current,earlier.valuation?.current??null);
      }
      for(const field of ['low_overlap','high_overlap']) assert.ok(0<=row[field]&&row[field]<=row.size);
      for(const k of ['ps_current','ps_history','ps_controlled'])
        assert.equal(Number.isFinite(row[k]),market==='CN');
      for(const k of ['current','controlled','adjusted','alignment','history','own','own_controlled'])
        assert.ok(Number.isFinite(row[k])&&Math.abs(row[k])<=1);
    }
  }
  for(const rows of Object.values(salesReview)) for(const r of rows) {
    assert.ok(Object.values(r).every(x=>Number.isFinite(x)||x===null));
    assert.ok(!['symbol','industry','ps','rd','sales','next_sales'].some(k=>Object.hasOwn(r,k)));
  }
});

test('Compare correlations on a shared scale with a zero line, including sign reversals',()=>{
  const {left,max}=chartScale();
  assert.equal(left(0),50);
  assert.equal(left(null),null);
  assert.equal(left(max),100);
  assert.equal(left(-max),0);
  for(const market of markets) for(const row of records(market)) for(const basis of bases)
    for(const v of readings(row,basis)) assert.ok(left(v)>0&&left(v)<100);
  for(const lang of ['en','zh']) {
    const fmt=format(lang);
    assert.deepEqual(readings(select('CN',null),'latest').map(fmt.rank),['−0.079','−0.015']);
    assert.deepEqual(readings(select('US',null),'latest').map(fmt.rank),['−0.132','−0.030']);
    assert.deepEqual(readings(select('US',2024),'latest').map(fmt.rank),['−0.081','+0.143']);
    assert.deepEqual(readings(select('CN',null),'own').map(fmt.rank),['+0.016','−0.028']);
    assert.deepEqual(readings(select('US',null),'own').map(fmt.rank),['+0.015','−0.071']);
  }
  assert.equal(select('CN',null).high_overlap,1477);
  assert.equal(select('CN',null).size,3257);
  assert.equal(select('US',null).low_overlap,39);
  assert.equal(select('US',null).size,82);
});

test('Forecast nested errors use three windows, omit the preceding cohort, keep missing values',()=>{
  for(const market of markets) {
    const raw=salesReview[market], tests=forecastRows(market);
    assert.deepEqual(tests.map(x=>x.year),[2022,2023,2024,null]);
    for(const early of raw.slice(0,2)) {
      assert.equal(early.train_n,null);
      for(const basis of bases) {
        assert.deepEqual(modelComparison(early,basis),{errors:[null,null,null],currentGain:null,historyGain:null});
      }
    }
    for(const row of tests.slice(0,3)) {
      assert.equal(row.train_end,row.year-2);
      assert.equal(row.train_n,raw.filter(r=>r.year<=row.train_end).reduce((s,r)=>s+r.n,0));
      const a=modelComparison(row,'latest'),b=modelComparison(row,'own');
      assert.deepEqual(a.errors.slice(0,2),b.errors.slice(0,2));
      assert.ok(Math.abs(a.errors[1]-a.errors[2]-a.historyGain)<1e-10);
    }
    const avg=modelComparison(tests.at(-1),'latest');
    assert.equal(avg.currentGain.toFixed(3),market==='CN'?'0.136':'0.203');
    assert.equal(avg.historyGain.toFixed(3),market==='CN'?'-0.004':'-0.135');
    assert.equal(modelComparison(tests.at(-1),'own').historyGain.toFixed(3),market==='CN'?'0.001':'0.054');
    assert.equal(tests.slice(0,3).filter(r=>modelComparison(r,'latest').historyGain>0).length,market==='CN'?1:0);
  }
});

test('Preserve selected market and year across research pages, search and language switch',()=>{
  for(const lang of ['zh','en']) {
    for(const market of markets) for(const {year} of records(market)) for(const basis of bases) {
      const state={market,year,basis};
      const url=new URL(salesLink(state,lang),'https://example.org');
      assert.equal(url.hash,'#'+lang);
      assert.deepEqual(salesState(url.searchParams),state);
    }
    for (const query of ['收入放缓','slowing sales','sales control']) {
      assert.equal(findTopics(query,lang)[0].href,'sales.html#'+lang);
    }
  }
  const invalid=salesState(new URLSearchParams('market=JP&year=2026&basis=__proto__'));
  assert.deepEqual(invalid,{market:'CN',year:null,basis:'latest'});
  assert.deepEqual(Object.keys(copy.en).sort(),Object.keys(copy.zh).filter(k=>k!=='titleParts').sort());
  for(const file of ['index','growth']) assert.ok(readFileSync(new URL('../docs/'+file+'.html',import.meta.url),'utf8').includes(file==='index'?'id="follow"':'id="sales-link"'));
});
