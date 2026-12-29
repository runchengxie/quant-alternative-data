import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {copy} from '../docs/cash-forecast-copy.mjs';
import {topic,findTopics} from '../docs/library.mjs';
import {cashForecast} from '../docs/cash-results.mjs';
import {cashReplay} from '../docs/cash-replay.mjs';
import {contrast,stats,summary,span,studyLink,view,historyFor,tableFor} from '../docs/cash-study.mjs';

const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,[a,b].join(' / '));

test('Both languages link the annual results and explain where the samples differ',()=>{
  assert.deepEqual(Object.keys(copy.en).sort(),Object.keys(copy.zh).sort());
  for(const lang of ['zh','en']){
    const method=topic('forecastMethods',lang);
    const filename='cash-forecast'+(lang==='zh'?'.zh-CN':'')+'.md';
    assert.ok(method.href.endsWith('/'+filename));
    const doc=readFileSync(new URL('../docs/'+filename,import.meta.url),'utf8');
    assert.ok(doc.includes(copy[lang].title));
    const {href}=topic('cashForecast',lang);
    assert.equal(href,'cash-forecast.html#'+lang);
    for(const query of ['营运资金 预测','working capital prediction']){
      assert.ok(findTopics(query,lang).some(r=>r.href===href));
    }
    for(const market of ['CN','US','replay']){
      const rows=market==='replay'?cashReplay.US_distinct:cashForecast[market];
      for(const row of rows.filter(r=>r.base!=null)){
        const pp=n=>(n*100).toFixed(market==='replay'?4:3);
        const scores=[row.base,row.total,row.split,row.base-row.split,row.total-row.split];
        const cells=[row.year,row.paired,row.train_n,...scores.map(pp)];
        assert.ok(doc.includes('|'+cells.join('|')+'|'),[market,lang,row.year].join(' '));
      }
    }
  }
});

test('Each annual score needs the same 30 pairs and two completed cohorts',()=>{
  for(const rows of [...Object.values(cashForecast),...Object.values(cashReplay)]) {
    assert.deepEqual(rows.map(r=>r.year),[2016,2017,2018,2019,2020,2021,2022,2023,2024]);
    for(const r of rows){
      const counts=[r.universe,r.dated,r.reported,r.complete,r.formed,r.observed,r.paired];
      assert.deepEqual([...counts].sort((a,b)=>b-a),counts);
      assert.ok(r.complete<=r.all_three && r.all_three<=Math.min(r.inventory,r.receivables,r.payables));
      const history=historyFor(rows,r.year);
      assert.equal(history.at(-1)?.year??null,r.train_end);
      assert.equal(history.length,r.train_years);
      assert.equal(history.reduce((a,h)=>a+h.paired,0),r.train_n);
      assert.ok(history.every(h=>h.year<r.year-1&&h.paired>=30));
      for(const k of ['base','total','split'])assert.equal(Number.isFinite(r[k]),r.paired>=30&&r.train_years>=2);
      for(const k of Object.keys(contrast)) {
        const d=span(r,k);
        if(r.base==null){assert.equal(d,null);continue}
        assert.ok(d.left>=0&&d.right<=100&&d.left<=d.right);
        if(d.pp>0)assert.equal(d.left,50);
        if(d.pp<0)assert.equal(d.right,50);
      }
    }
  }
  const us=cashForecast.US.at(-1);
  assert.deepEqual([us.universe,us.dated,us.all_three,us.complete,us.observed,us.paired],[186,166,44,41,38,38]);
  assert.deepEqual(historyFor(cashForecast.US,2022).map(r=>r.year),[2018,2020]);
  assert.equal(cashForecast.US[3].paired,28);
  assert.equal(cashForecast.US_distinct.at(-1).universe,183);
  for(const k of ['paired','train_n','base','total','split'])
    assert.deepEqual(cashForecast.US.map(r=>r[k]),cashForecast.US_distinct.map(r=>r[k]));
});

test('Equal-year averages, direction, and every leave-one-year-out comparison',()=>{
  const cn=cashForecast.CN, us=cashForecast.US;
  assert.equal(summary(cn).paired,22127);
  assert.equal(summary(us).paired,113);
  near(summary(cn).base*100,18.19046028560313);
  near(summary(cn).total*100,17.804212122694707);
  near(summary(cn).split*100,17.96279819425517);
  for(const [rows,k,w,value] of [[cn,'split',6,.22766209134795],[cn,'total',6,.38624816290842],
                                  [cn,'extra',0,-.15858607156],[us,'split',2,-.0638984432522],
                                  [us,'total',3,.17075646890448],[us,'extra',1,-.23465491215671]]){
    const s=stats(rows,k);
    assert.equal(s.wins,w);
    near(s.gain,value);
    const [from,to]=contrast[k], usable=rows.filter(r=>r.base!=null);
    for(const {year,mean} of s.omissions) {
      const rest=usable.filter(r=>r.year!==year);
      near(mean,rest.reduce((x,r)=>x+(r[from]-r[to])*100,0)/rest.length);
    }
  }
  assert.ok(stats(us,'split').omissions.find(o=>o.year===2022).mean>0);
});

test('Deep links preserve the market, year, model and joint filing preference',()=>{
  assert.deepEqual(view(new URLSearchParams('market=JP&test=invalid&year=2031&exclude=1')),
                   {market:'CN',year:null,test:'split',exclude:false});
  for(const market of ['CN','US','replay'])for(const test of Object.keys(contrast)) {
    for(const year of [null,2016,2019,2024])for(const lang of ['zh','en'])for(const exclude of [true,false]){
      const state={market,test,year,exclude};
      const url=new URL(studyLink(state,lang),'https://example.org/');
      assert.equal(url.hash,'#'+lang);
      assert.deepEqual(view(url.searchParams),{...state,exclude:market!=='CN'&&exclude});
    }
  }
});

test('Additional US companies have their own training set, default exclusions and yearly scores',()=>{
  const state=view(new URLSearchParams('market=US&sample=additional&test=extra'));
  assert.deepEqual(state,{market:'replay',year:null,test:'extra',exclude:true});
  const fair=tableFor(state), all=tableFor({...state,exclude:false});
  assert.equal(fair,cashReplay.US_distinct);
  assert.equal(all,cashReplay.US);
  assert.equal(tableFor(view(new URLSearchParams('market=US'))),cashForecast.US);
  assert.equal(tableFor(view(new URLSearchParams('sample=additional'))),cashForecast.CN);
  assert.ok(fair.every((r,i)=>r.universe===5287&&all[i].universe-r.universe===144));
  assert.equal(summary(fair).paired,2577);
  assert.equal(summary(all).paired,2613);
  const first=fair.find(r=>r.base!==null);
  assert.deepEqual([first.year, first.train_n, first.train_end], [2019,489,2017]);
  const primary=stats(fair,'split'), secondary=stats(fair,'extra');
  near(primary.gain,.09480531019054628);
  near(secondary.gain,.0005294457888029);
  assert.deepEqual([primary.n,primary.wins,secondary.wins],[6,4,2]);
  assert.ok(primary.low>0&&secondary.low<0&&secondary.high>0);
  for(const t of Object.values(copy)){
    assert.match(t.readings.replay,/0\.0005/);
    assert.match(t.includingShared,/2,613/);
    assert.equal(t.coverage.replay.length,4);
  }
});
