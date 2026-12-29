import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {annual,average,format,influence,markets,matched,models,openStudy,stress,summary,switched,sync,view,years} from '../docs/rank-model.mjs';
import {captions,allocation,scale,verdict} from '../docs/rank-cover.mjs';
import {comparisons} from '../docs/rank-evidence.mjs';
import {copy} from '../docs/rank-copy.mjs';
import {korea} from '../docs/kr-evidence.mjs';
import {findTopics,topic} from '../docs/library.mjs';

const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,a+' vs '+b);
const baseline=view(new URLSearchParams());

test('All and only reconciled market-year aggregates, with each market kept separate',()=>{
  const bytes=readFileSync(new URL('../docs/rank-evidence.mjs',import.meta.url));
  assert.equal(createHash('sha256').update(bytes).digest('hex'),'1b680da4a6057f60495d1a22202a6ebe005ef0cabe4e393d9e4530c7cb9ae24b');
  assert.equal(comparisons.length,66);
  for(const r of comparisons) {
    const {market,model,...numeric}=r;
    assert.ok(markets.includes(market)&&models.includes(model));
    assert.deepEqual(Object.keys(numeric),["year","lag","train","last","formed","scored","groups","base","error","gain","error_low","error_high","slots","changed","missing_in","missing_out","pick_low","pick_high","middle","rerank_low","rerank_high"]);
    assert.ok(Object.values(numeric).every(Number.isFinite));
    assert.ok(r.scored<=r.formed&&r.scored>=30&&r.groups>0&&r.train>0);
    assert.ok(r.slots<=r.formed/5&&r.slots>=r.groups);
    assert.equal(r.last,r.year-1-r.lag);
    assert.ok(r.gain>0&&r.error_low<=r.error_high&&r.rerank_low<=r.rerank_high);
    close(r.gain,r.base-r.error);
    close((r.error_low+r.error_high)/2,r.gain*r.scored/r.formed);
    close(r.pick_high-r.pick_low,r.missing_in+r.missing_out);
    close(r.middle,(r.pick_low+r.pick_high)/2);
    close(stress(r,50).value,r.pick_low);
    assert.ok(Math.max(r.missing_in,r.missing_out)<=r.changed&&r.changed<=100);
    if(market==='KR'){
      const old=korea.name.find(x=>x.year===r.year),prefix=r.lag?'late_':'';
      close(r.base,old[prefix+'base']);
      close(r.error,old[prefix+(model==='cash'?'direct':'extra')]);
      assert.equal(r.formed,old.formed);
      assert.equal(r.scored,old.scored);
    }
  }
});
test('Per-year scales contain every plotted bar and the matched timing comparison uses five common years',()=>{
  for(const market of markets)for(const lag of [0,1])for(const model of models){
    const state={market,lag,model,year:null},rows=annual(state),avg=summary(state);
    assert.deepEqual(rows.map(r=>r.year),years(state));
    assert.equal(avg.n,6-lag);
    assert.equal(avg.rerank_low>0,market==='CN');
    assert.ok(avg.rerank_high>0);
    const s=scale(rows);
    assert.ok(s.point(0)>0&&s.point(0)<100);
    for(const r of [...rows,avg]) {
      assert.ok(s.width(r.gain)>0&&s.width(r.gain)<=100);
      assert.ok(s.point(r.rerank_low)>=0&&s.point(r.rerank_high)<=100);
    }
    const pair=matched(state);
    assert.equal(pair[0].n,5);
    assert.deepEqual(pair[0],average(annual({...state,lag:0}).slice(1)));
    assert.deepEqual(pair[1],average(annual({...state,lag:1})));
    assert.equal(pair[0].scored,pair[1].scored);
    assert.equal(pair[0].slots,pair[1].slots);
  }
});
test('China reverses in FY2024 even though forecast error fell. The six-year average has a different sign',()=>{
  const r=summary(baseline);
  assert.deepEqual([r.year,r.slots,r.formed-r.scored],[2024,814,19]);
  close(r.changed*r.slots/100,94);
  assert.equal(stress(r,50).mass,0);
  close(r.gain,.2093588424073767);
  close(r.middle,-.08829514336122253);
  close(switched(baseline)[0],r.rerank_low*814/94);
  close(switched({...baseline,year:null})[0],1.486628544282554);
  assert.ok(r.rerank_low<r.middle&&r.rerank_high>r.middle&&r.rerank_high<0);
  const roll=influence(baseline);
  assert.equal(roll.length,6);
  assert.equal(roll[0].excluded,2022);
  assert.equal(roll[0].rerank_low.toFixed(3),'0.021');
  const totals=markets.map(market=>summary({...baseline,market,year:null}));
  assert.deepEqual(totals.map(r=>[r.formed,r.scored,r.slots]),[[22770,22401,4052],[15246,13383,2944],[9432,8606,1726]]);
  assert.deepEqual(totals.map(r=>r.changed.toFixed(1)),['13.0','16.0','19.0']);
  assert.deepEqual(totals.map(r=>r.gain.toFixed(3)),['0.227','0.743','0.473']);
  assert.deepEqual(totals.map(r=>stress(r,0).threshold?.toFixed(2)),[undefined,'49.57','39.77']);
  for(const r of totals.slice(1))close(stress(r,stress(r,0).threshold).value,0);
  for(const v of [-1,51,NaN])assert.throws(()=>stress(r,v),RangeError);
});
test('Cover queries do not collide with earlier editions. Mean selection and localized descriptions survive links',()=>{
  const p=new URLSearchParams('sector=steel&lang=zh&market=US&year=2019&model=gap&lag=1');
  assert.deepEqual(view(p,true),baseline);
  assert.equal(view(p).year,2024);
  assert.deepEqual(view(new URLSearchParams('year=2020foo&market=unknown&lag=x')),baseline);
  for(const lang of ['zh','en']){
    const t={...captions[lang],...copy[lang]};
    const state={...baseline,year:null,market:'KR'},s=summary(state);
    assert.equal(Object.keys(t).length,Object.keys(captions[lang]).length+Object.keys(copy[lang]).length);
    assert.match(allocation(s,t,format(lang)),/19\.0%/);
    assert.equal(verdict(s,t),t.open);
    assert.equal(verdict(summary(baseline),t),t.below);
    assert.equal(verdict(summary({...state,market:'CN'}),t),t.above);
    const link=new URL(openStudy(state,lang),'https://example.org/');
    assert.equal(link.hash,'#'+lang);
    assert.deepEqual(view(link.searchParams),state);
    sync(p,state,true);
    assert.equal(p.get('market'),'US');
    assert.equal(p.get('sector'),'steel');
    assert.deepEqual(view(p,true),state);
    for(const query of ['盈利排名','top fifth'])assert.ok(findTopics(query,lang).some(r=>r.href===topic('profitRanks',lang).href));
    assert.ok(topic('rankMethods',lang).href.endsWith(lang==='zh'?'profit-ranks.zh-CN.md':'profit-ranks.md'));
  }
});
