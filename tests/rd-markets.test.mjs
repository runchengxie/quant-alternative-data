import {test} from 'node:test';
import assert from 'node:assert/strict';
import {filings} from '../docs/rd-cases.mjs';
import {text as article} from '../docs/growth-copy.mjs';
import {parts,caseState,sourceUrl} from '../docs/spending-model.mjs';
import {results} from '../docs/rd-results.mjs';
import {format,growthScale,growthState,markets,observations,researchLink,selected,slower,stages} from '../docs/growth-model.mjs';
import {findTopics} from '../docs/library.mjs';
import {companies,caseLink} from '../docs/rd-companies.mjs';

test('Use common fiscal years with distinct samples and no pooled firm weights',()=>{
  assert.deepEqual(markets,['CN','US']);
  for(const [market,n,formations,slow] of [['CN',16108,16295,5],['US',400,419,4]]) {
    const series=observations(market), rows=series.slice(0,-1);
    assert.deepEqual(series.map(r=>r.year),[2020,2021,2022,2023,2024,null]);
    assert.equal(rows.reduce((a,r)=>a+r.n,0),n);
    assert.equal(rows.reduce((a,r)=>a+r.formed,0),formations);
    assert.equal(slower(market),slow);
    for(const side of ['high','low']) {
      assert.equal(series.at(-1).groups[side],rows.reduce((a,r)=>a+r.groups[side],0)/5);
    }
    for(const r of series) {
      assert.ok(r.current<0&&r.raw>0);
      assert.ok(stages.every(k=>Math.abs(r[k])<=.4));
      assert.equal('valuation' in r,market==='CN');
    }
    assert.ok(Math.abs(series.at(-1).own)<.02);
    const omitted=rows.map(skip=>rows.filter(r=>r!==skip).reduce((s,r)=>s+r.current,0)/4);
    const [min,max]=results[market].summary.leave_one_out;
    assert.ok(Math.abs(min-Math.min(...omitted))<1e-10);
    assert.ok(Math.abs(max-Math.max(...omitted))<1e-10);
  }
  const example=selected('US',2022);
  assert.ok(example.groups.high>example.groups.low);
  assert.equal(example.groups.size,17);
  assert.equal(example.groups.low_missing,2);
  for(const lang of ['en','zh']) {
    const f=format(lang);
    const note=article[lang].exception(f.count(example.n),f.rank(example.current));
    assert.match(note,/82.*−0\.014/);
    assert.equal(f.rate(example.groups.high),'11.56%');
    assert.equal(f.rate(example.groups.low),'10.54%');
  }
  assert.ok(selected('CN',2023).groups.high<0);
});

test('Charts use a common scale, keep a real zero and distinguish missing numbers',()=>{
  const {min,max,bottom,ticks}=growthScale();
  assert.ok(min<0&&max>0&&ticks.includes(0));
  assert.equal(bottom(min),0);
  assert.equal(bottom(max),100);
  for(const market of markets) for(const r of observations(market)) {
    assert.ok([r.groups.high,r.groups.low].every(v=>bottom(100*v)<=100&&bottom(100*v)>=0));
  }
  for(const lang of ['zh','en']) {
    const f=format(lang);
    assert.equal(f.rate(0),'0.00%');
    assert.equal(f.rate(null),'—');
    assert.equal(f.rank(0),'0.000');
    assert.equal(f.rate(selected('CN',null).groups.high),'3.92%');
    assert.equal(f.rate(selected('US',null).groups.low),'12.55%');
  }
});

test('Only known years, markets, companies and definitions are selectable',()=>{
  assert.deepEqual(growthState(new URLSearchParams('year=2025&market=JP&stage=__proto__')),
    {market:'CN',year:null,stage:'current'});
  assert.deepEqual(caseState(new URLSearchParams('year=2026&company=toString')),
    {company:'nintendo',year:2025});
  for(const lang of ['zh','en']) for(const market of markets) for(const {year} of observations(market)) {
    for(const stage of stages) {
      const url=new URL(researchLink({market,year,stage},lang),'https://example.org/');
      assert.deepEqual(growthState(url.searchParams),{market,year,stage});
      assert.equal(url.hash,'#'+lang);
    }
  }
});

test('Every plotted period has a located primary source and traceable arithmetic',()=>{
  assert.deepEqual(Object.keys(filings),Object.keys(companies));
  for(const [id,{rows,ticker}] of Object.entries(filings)) {
    assert.equal(rows.length,8);
    assert.equal(ticker,companies[id][0]);
    for(const [i,r] of rows.entries()) {
      assert.equal(Number(r.end.slice(0,4)),2018+i);
      assert.equal(r.rd/r.sales,r.intensity);
      assert.ok(sourceUrl(r,r.rdPage).endsWith('#page='+r.rdPage));
      if(!r.salesPage) assert.equal(id,'capcom');
      const change=parts(rows[i-1],r);
      if(i===0||r.previous) assert.equal(change,null);
      else assert.ok(Math.abs(change.total-change.budget-change.sales)<1e-10);
      for(const lang of ['zh','en']){
        const url=new URL(caseLink(id,lang,i+2018),'https://example.org/');
        assert.deepEqual(caseState(url.searchParams),{company:id,year:i+2018});
        assert.equal(findTopics(ticker,lang)[0].href,caseLink(id,lang));
      }
      if(i<2||id==='capcom'&&[4,5].includes(i)) assert.equal(r.stock,undefined);
      else {
        const a=rows[i-1], b=rows[i-2];
        assert.equal(r.own,r.intensity+.8*a.intensity+.64*b.intensity);
        assert.equal(r.stock,(r.rd+.8*a.rd+.64*b.rd)/r.sales);
      }
    }
  }
  const r=filings.capcom.rows[4];
  assert.equal(r.end,r.previous.end);
  assert.equal(r.sales,r.previous.sales);
  assert.equal(r.previous.rd,1877);
  assert.equal(r.rd,29862);
  const n=parts(...filings.nintendo.rows.slice(-2));
  assert.deepEqual([n.budget,n.sales,n.total].map(v=>v.toFixed(2)),['0.36','3.74','4.10']);
  assert.equal(filings.lenovo.rows[7].end,'2025-03-31');
  assert.equal(filings.lenovo.rows[7].reportYear,2025);
});
