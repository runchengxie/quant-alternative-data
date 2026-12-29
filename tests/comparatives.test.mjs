import {test} from 'node:test';
import assert from 'node:assert/strict';
import {comparisons,comparison,change,compareLink,timeline,passes} from '../docs/comparatives.mjs';
import {pairStudy} from '../docs/revenue-pairs.mjs';
import {copy} from '../docs/reading-copy.mjs';
import {sourceLink} from '../docs/reading-model.mjs';
import {findTopics} from '../docs/library.mjs';

test('Notice dates cannot backdate later amounts for Wannianqing',()=>{
  const r=comparison('000789');
  assert.equal(change(r),-3552185611);
  const latest=timeline(r);
  assert.deepEqual(latest.rows[2],[103248170827,103248170827]);
  assert.equal(r.rows[1][1]-r.rows[1][0],change(r));
  assert.equal((latest.rates[1]-latest.rates[0]).toFixed(3),'0.104');
  assert.deepEqual(latest.rates.map(r=>r.toFixed(2)),['17.33','17.44']);
  assert.deepEqual(passes(latest,1733),[true,true]);
  assert.deepEqual(passes(latest,1740),[false,true]);
  assert.deepEqual(passes(latest,1743),[false,true]);
  assert.deepEqual(passes(latest,1744),[false,false]);
  for(const [i,document] of latest.sources.entries()) {
    const t=timeline(r,document.date);
    assert.equal(t.step,i);
    assert.equal(t.visible.length,i+1);
    assert.ok(t.visible.every(d=>d.date<=document.date));
    assert.ok(t.rows.every(row=>row.length===(i===3?2:1)));
    assert.equal(t.rates.length,i===3?2:1);
  }
  for(const lang of ['en','zh']) {
    assert.ok(findTopics('毛利率',lang).some(d=>d.href===compareLink(r,lang)));
    const item=copy[lang].history.items[r.id];
    assert.equal(item.steps.length,latest.sources.length);
    assert.equal(item.stages.length,latest.sources.length-1);
    assert.ok(!item.stages.join(' ').includes('17.44'));
  }
});

test('Direct links between notices show only disclosures already on file',()=>{
  const r=comparison('000789');
  for(const [at,index] of [['2025-04-22',-1],['2026-01-23',0],['2026-02-01',1],
    ['2026-02-30',-1],['',-1],['bad-date',-1],['2026-03-26',2],['2026-12-28',3],[null,3]]) {
    const view=timeline(r,at);
    assert.equal(view.step,index,at);
    assert.equal(view.visible.length,index+1);
    assert.equal(view.later,index===3);
    assert.equal(view.rates.length,index<0?0:index===3?2:1);
    assert.ok(view.rows.every(row=>row.length===view.rates.length));
  }
});

test('Both readers and each subsequent screen retain their denominators',()=>{
  const {pairs,single,stages,prompt}=pairStudy;
  assert.equal(pairs-single,1);
  assert.equal(single,949);
  assert.deepEqual(Object.keys(stages),['numeric','currency','issuer','stable','screened','retrieved']);
  assert.deepEqual(Object.values(stages).map(r=>r.reduce((s,n)=>s+n)),[779,481,284,265,263,251]);
  assert.deepEqual(stages.screened,[251,0,12]);
  assert.deepEqual(prompt.different,[30,1,0]);
  assert.deepEqual(prompt.equal,[16,637,95]);
  assert.deepEqual(Object.values(prompt).map(r=>r.reduce((s,n)=>s+n)),stages.numeric);
  Object.values(stages).forEach((row,i,sets)=>{
    assert.equal(row.length,3);
    assert.ok(row.every((n,j)=>Number.isSafeInteger(n)&&n>=0&&(!i||n<=sets[i-1][j])));
  });
});

test('Do not turn a blank premium into a zero or splice a later figure into an original',()=>{
  const annual=comparison('002567'),nine=comparison('002567-9m');
  assert.equal(comparison('other'),undefined);
  assert.equal(annual.code,nine.code);
  for(const [record,gap] of [[annual,1317728316],[nine,904398922]]) {
    const [[total,later],[line,comparative],[premium,reprinted]]=record.rows;
    assert.equal(total,later);
    assert.equal(line+premium,total);
    assert.equal(comparative,total);
    assert.equal(change(record),gap);
    assert.equal(reprinted,null);
  }
  assert.equal(sourceLink(nine.original),'https://static.cninfo.com.cn/finalpage/2021-10-28/1211401758.PDF#page=14');
  assert.equal(sourceLink(nine.later),'https://static.cninfo.com.cn/finalpage/2022-10-31/1214963678.PDF#page=6');
});

test('The changes in two activities explain the revenue increase, not the elimination amount',()=>{
  const record=comparison('000785');
  const [[original,later],[rental,updated],[other,revised]]=record.rows;
  assert.equal(updated-rental,2092028245);
  assert.equal(revised-other,803233007);
  assert.equal(original-rental-other,later-updated-revised);
  assert.equal(change(record),2895261252);
  assert.equal(993763408+2887756549-change(record),986258705);
});

test('All period selections have two dated primary links and bilingual notes',()=>{
  for(const record of comparisons) {
    assert.equal(comparison(record.id),record);
    assert.ok(record.original.date<record.later.date);
    assert.ok(record.rows.flat().every(v=>v===null||Number.isSafeInteger(v)));
    for(const lang of ['en','zh']) {
      const t=copy[lang].history;
      const item=t.items[record.id];
      assert.ok(item.name&&item.title&&item.intro&&item.note);
      assert.equal(item.labels.length,record.rows.length);
      assert.equal(compareLink(record,lang),'reading.html?compare='+record.id+'#'+lang);
      for(const term of [record.code,item.name.split(' · ')[0]]) {
        assert.ok(findTopics(term,lang).some(r=>r.href===compareLink(record,lang)));
      }
    }
  }
});
