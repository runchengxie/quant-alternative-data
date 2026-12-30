import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {selection} from '../docs/rd-selection-data.mjs';
import {copy} from '../docs/rd-selection-copy.mjs';
import {salesReview} from '../docs/sales-results.mjs';
import {findTopics,topic} from '../docs/library.mjs';
import {years,rules,view,sync,detail,means,contrasts,yearData,changeCount,isRankCover,interval} from '../docs/rd-selection-model.mjs';
import {format} from '../docs/rank-model.mjs';

function close(a,b){assert.ok(Math.abs(a-b)<2e-8,a+' vs '+b)}
const sum=a=>a.reduce((acc,b)=>acc+b,0);
const average=a=>sum(a)/a.length;
test('All 2024 switches have outcomes but six broad ranks remain unknown',()=>{
  const {panel,d}=yearData({year:2024,rule:'original'});
  assert.equal(panel.accuracy.all.formed-panel.accuracy.all.observed,6);
  assert.equal(d.missing_in+d.missing_out,0);
  for(const lang of ['en','zh']){
    const f=format(lang);
    assert.equal(interval(f,d.pick_low,d.pick_high),'−4.471');
    assert.equal(interval(f,d.rerank_low,d.rerank_high),f.range(d.rerank_low,d.rerank_high));
    assert.match(copy[lang].bounds('−4.471',0,'range',6),/6/);
  }
});
test('A sealed anonymous research module exactly reproduces the sales-only and current R&D baselines',()=>{
  const check=JSON.parse(readFileSync(new URL('../artifacts/studies/rd-selection.json',import.meta.url),'utf8'));
  const content=readFileSync(new URL('../docs/rd-selection-data.mjs',import.meta.url),'utf8');
  assert.equal(createHash('sha256').update(content).digest('hex'),check.chart);
  assert.doesNotMatch(content,/[0-9a-f]{64}|[0-9]{6}\.(SH|SZ)|symbol|checks|\.pdf/i);
  assert.deepEqual(years,[2022,2023,2024]);
  for(const d of selection) {
    const old=salesReview.CN.find(r=>r.year===d.year);
    const {all}=d.accuracy;
    assert.deepEqual([d.train,all.formed,all.observed],[old.train_n,old.formed,old.n]);
    assert.equal(all.formed,sum(Object.values(d.status)));
    close(all.base,old.mae_history*100);
    close(all.error,old.mae_current*100);
    const s=d.support;
    assert.equal(s.used_firms+s.small_firms+s.short_firms,d.accuracy.read.formed);
    assert.equal(s.small_slots,0);
    assert.ok(s.short_slots>0);
    for(const rule of rules){
      const filtered=d.accuracy[rule],out=d.accuracy['outside_'+rule];
      for(const k of ['formed','observed'])assert.equal(filtered[k]+out[k],d.accuracy.read[k]);
      assert.equal(filtered.formed,d.status.original+(rule==='both'?d.status.added:0));
      for(const k of ['base','error','gain']) {
        close(d.accuracy.read[k],(filtered[k]*filtered.observed+out[k]*out.observed)/d.accuracy.read.observed);
      }
    }
    for(const q of Object.values(d.accuracy)) {
      close(q.base-q.error,q.gain);
      close((q.error_low+q.error_high)/2,q.gain*q.observed/q.formed);
    }
  }
});

test('Both screens have identical eligible sectors, scores and place counts',()=>{
  for(const year of years) {
    const [first,second]=rules.map(rule=>yearData({year,rule}));
    assert.equal(first.slots,second.slots);
    assert.equal(first.sh[0],second.sh[0]);
    for(const {panel,sh,sz,slots,m,d} of [first,second]){
      assert.equal(panel.support.used_slots,slots);
      assert.ok(sh.every((v,i)=>v+sz[i]===slots));
      assert.equal(m.screen_sh,m.matched_sh);
      for(const name of contrasts){
        const pair=m[name];
        assert.equal(pair.slots,slots);
        close(pair.changed,changeCount(pair)*100/slots);
        close(pair.missing_in+pair.missing_out,pair.pick_high-pair.pick_low);
        assert.ok(pair.rerank_low<=pair.rerank_high);
        assert.ok(pair.changed>=0&&pair.changed<=100);
      }
      close(d.middle,m.matched_free.middle+m.screen_matched.middle);
      assert.ok(m.matched_free.changed+m.screen_matched.changed+1e-7>=d.changed);
    }
  }
  assert.deepEqual(years.map(year=>yearData({year,rule:'original'}).count),[105,102,110]);
  const r=yearData({year:2024,rule:'original'});
  assert.deepEqual(r.sh,[102,1]);
  assert.deepEqual(r.sz,[119,220]);
  assert.equal(changeCount(r.m.matched_free),101);
  assert.equal(changeCount(r.m.screen_matched),11);
  assert.notEqual(r.d.rerank_low,r.d.rerank_high);
  assert.equal(r.d.pick_low,r.d.pick_high);
  assert.deepEqual(yearData({year:2024,rule:'both'}).sh,[102,8]);
  assert.equal(yearData({year:2022,rule:'original'}).sh[1],0);
  assert.ok(yearData({year:2022,rule:'both'}).d.rerank_high>0);
  assert.ok(yearData({year:2023,rule:'original'}).panel.accuracy.original.error_low<0);
});

test('Every two-year mean and the full mean keep the historical forecasts fixed',()=>{
  for(const rule of rules)for(const skip of [...years,null]){
    const rows=selection.filter(r=>r.year!==skip);
    const report=means(rule,skip);
    for(const name of contrasts)for(const key of Object.keys(report[name]))
      close(report[name][key],average(rows.map(r=>r.comparisons[rule][name][key])));
    for(const group of Object.keys(report.gain))close(report.gain[group],average(rows.map(r=>r.accuracy[group].gain)));
    assert.ok(report.screen_free.rerank_high<0);
  }
  const primary=means('original');
  assert.ok(primary.screen_matched.rerank_low>0);
  assert.ok(primary.screen_free.changed>50);
  assert.ok(means('both').screen_free.changed<50);
});

test('Front-page state is separate from old cover links, and two editions are searchable',()=>{
  for(const year of years)for(const rule of rules)for(const lang of ['en','zh']){
    const state={year,rule},params=new URLSearchParams('keep=yes');
    assert.deepEqual(view(sync(params,state,true),true),state);
    assert.equal(params.get('keep'),'yes');
    assert.ok(!params.has('year')&&!isRankCover(params));
    const url=new URL(detail(state,lang),'https://example.org/');
    assert.deepEqual(view(url.searchParams),state);
    assert.equal(url.hash,'#'+lang);
    assert.ok(copy[lang].notes[rules.indexOf(rule)].length);
    assert.equal(copy[lang].pairs.length,3);
    assert.ok(findTopics('110',lang).some(x=>x.key==='selection'));
    assert.equal(topic('selection',lang).href,'rd-selection.html#'+lang);
    assert.ok(topic('selectionMethods',lang).href.endsWith(lang==='en'?'rd-selection.md':'rd-selection.zh-CN.md'));
  }
  for(const old of ['story=ranks','rankYear=2022','rankMarket=KR'])assert.ok(isRankCover(new URLSearchParams(old)));
  assert.deepEqual(view(new URLSearchParams('year=2023.1&rule=__proto__')),{year:2024,rule:'original'});
});
