import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {modes,periods,years,mean,sum,view,sync,sample,forecasts,summary,bands,absence} from '../docs/kr-model.mjs';
import {korea} from '../docs/kr-evidence.mjs';
import {copy} from '../docs/kr-copy.mjs';
import {findTopics,topic} from '../docs/library.mjs';

const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,a+' vs '+b);
test('Korean figures contain only annual aggregates from the reconciled snapshot',()=>{
  const bytes=readFileSync(new URL('../docs/kr-evidence.mjs',import.meta.url));
  assert.equal(createHash('sha256').update(bytes).digest('hex'),'c132607fc0961672937ae064b4664313ac9f0ba0811477287a73a1f73269f356');
  assert.deepEqual(Object.keys(korea),['coverage','name','code']);
  const cover=Object.values(korea.coverage);
  assert.equal(cover.length,10);
  assert.equal(sum(cover,'broad'),17785);
  assert.equal(cover.reduce((n,r)=>n+r.status.ok,0),16290);
  for(const [year,r] of Object.entries(korea.coverage)){
    assert.equal(Object.values(r.status).reduce((a,b)=>a+b),r.records);
    assert.equal(r.implicit,+year>=2023?r.status.ok:0);
  }
  for(const match of modes)for(const row of sample({match})){
    assert.ok(Object.values(row).every(v=>v===null||Number.isFinite(v)));
    assert.ok(!('missing_gain' in row));
    assert.equal(row.formed,row.available+row.missing_outcome+(match==='name'?row.renamed:0));
    assert.equal(row.scored,row.same+row.different+row.missing);
    assert.equal(row.scored,row.comparable);
    assert.ok(row.scored>=30&&row.scored<=row.available);
    assert.ok(row.raw<0&&row.raw>=-.22&&row.partial>0&&row.partial<=.22);
  }
});

test('Pairing rules, score denominators and label delays survive switching years',()=>{
  assert.deepEqual(years,[2019,2020,2021,2022,2023,2024]);
  for(const match of modes){
    const rows=sample({match});
    assert.equal(rows.length,9);
    assert.deepEqual(forecasts({match}).map(r=>r.year),years);
    for(const row of rows){
      if(row.year<2019){
        assert.equal(row.gain,undefined);
        continue;
      }
      assert.equal(row.last,row.year-1);
      assert.equal(row.train,sum(rows.filter(r=>r.year<row.year),'scored'));
      if(row.year===2019)assert.equal(row.late_gain,undefined);
      else {
        assert.equal(row.late_last,row.year-2);
        assert.equal(row.late_train,sum(rows.filter(r=>r.year<row.year-1),'scored'));
        close(row.late_gain,row.late_base-row.late_extra);
      }
      assert.ok(row.flow_gain>row.gain&&row.gain>0&&row.flow_gain<=.8);
    }
    for(const year of periods){
      const state={match,year},r=summary(state);
      assert.equal(absence(state).reduce((a,b)=>a+b),r.formed-r.scored);
      close(r.gain,r.base-r.extra);
      close(r.flow_gain,r.base-r.direct);
      close(r.versus_gain,r.extra-r.direct);
      for(const {low,high,gain} of bands(state)){
        assert.ok(low<=high);
        if(year!==null)close((low+high)/2,gain*r.scored/r.formed);
      }
    }
  }
  for(let i=0;i<9;i++)assert.equal(korea.name[i].formed,korea.code[i].formed);
});

test('The six-year means are not pooled. Direct cash helps in this sample with an adverse FY2019 bound',()=>{
  const state={year:null,match:'name'},r=summary(state);
  assert.deepEqual([r.formed,r.scored,...absence(state)],[9432,8606,359,363,104]);
  assert.equal(summary({...state,match:'code'}).scored,9018);
  close(r.gain,0.21753351313208552);
  close(r.flow_gain,0.4726160434341724);
  close(r.lower,-0.020188321073854893);
  close(r.flow_lower,0.14200344491182612);
  close(r.versus_lower,0.03860245797767271);
  close(mean(korea.name,'partial'),0.14816489283250436);
  assert.ok(bands({...state,year:2019})[1].low<0);
  assert.ok(bands({...state,match:'code'})[0].low>0);
  const pooled=forecasts(state).reduce((s,row)=>s+row.scored*row.gain,0)/r.scored;
  assert.ok(Math.abs(pooled-r.gain)>.0001);
});

test('Bilingual links, deep links and manual overview',()=>{
  assert.deepEqual(view(new URLSearchParams('year=2018&match=other')),{match:'name',year:null});
  assert.deepEqual(Object.keys(copy.en).filter(k=>k!=='titleParts').sort(),Object.keys(copy.zh).filter(k=>k!=='titleParts').sort());
  for(const match of modes)for(const year of periods){
    const query=new URLSearchParams('year=2025&match=bad&theme=dark');
    sync(query,{year,match});
    assert.deepEqual(view(query),{year,match});
    assert.equal(query.get('theme'),'dark');
  }
  for(const lang of ['zh','en']){
    assert.equal(topic('korea',lang).href,'kr-cash.html#'+lang);
    assert.ok(topic('koreaMethods',lang).href.endsWith(lang==='zh'?'kr-cash.zh-CN.md':'kr-cash.md'));
    assert.ok(findTopics('KOSDAQ',lang).some(r=>r.href===topic('korea',lang).href));
  }
});
