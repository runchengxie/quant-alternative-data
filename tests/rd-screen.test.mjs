import test from 'node:test';
import assert from 'node:assert/strict';
import {topic,findTopics} from '../docs/library.mjs';
import {coverage as c} from '../docs/rd-screen-data.mjs';
import {copy} from '../docs/rd-screen-copy.mjs';
import {annual,boards,chartRow,counts,markets,panel,recent,rules,sync,view,years}
  from '../docs/rd-screen-model.mjs';

const sum=(rows,i)=>rows.reduce((n,r)=>n+r[i],0);
test('The approved frame retains duplicate versions, earlier pilot years, blank layouts and timeouts separately',()=>{
  const [n,read,thin,registered]=c.archive;
  assert.equal(n+6,12642);
  assert.equal(n,c.pilot[0]+c.otherYears+c.expansion[0]);
  assert.equal(read,c.pilot[0]+c.otherYears+c.expansion[1]);
  assert.deepEqual(c.failures,[2,6,0,0]);
  assert.equal(n-read,c.failures.reduce((a,b)=>a+b,0));
  assert.equal(thin,1);
  assert.ok(registered<=read);
  assert.deepEqual(c.pilot,[100,100,73,95,95,93]);
  assert.deepEqual(c.draw,[69,15210]);
  const all=markets.flatMap(m=>c.annual[m]);
  for(let i=1;i<=5;i++)assert.equal(sum(all,i),c.expansion[i]);
  assert.equal(c.expansion[6]-c.expansion[7],c.expansion[5]-c.expansion[4]);
  assert.equal(c.expansion[1]-c.withoutExample[0],3);
  assert.equal(c.expansion[4],c.withoutExample[3]);
  assert.equal(c.expansion[5]-c.withoutExample[4],2);
  assert.equal(annual('SZ',2015).read,3);
});

test('Recent exchange totals match the four code prefixes and the independent period total',()=>{
  const rows=boards.map(b=>c.boards[b]);
  for(let k=0;k<5;k++)assert.equal(sum(rows,k),c.recent[k]);
  for(const m of markets){
    const pair=m==='SZ'?rows.slice(0,2):rows.slice(2);
    assert.deepEqual(counts(c.recent.map((_,i)=>sum(pair,i))),recent(m));
    const five=panel(m,'five'),change=panel(m,'change');
    assert.equal(change.end-change.start,change.gain-change.loss);
    assert.ok(five.always<=five.both&&five.both<=five.codes);
    for(const key of ['five','change'])assert.ok(panel(m,key,true).codes<=panel(m,key).codes);
  }
  assert.equal(recent('SZ').hit,5240);
  assert.equal(recent('SH').hit,9);
  assert.equal(panel('SZ','change').gain,682);
  assert.equal(panel('SZ','change',true).gain,42);
  assert.equal(c.paired.cells,127);
  assert.equal(c.paired.SH[1],0);
  for(const m of markets)assert.ok(c.paired[m][0]>=5*c.paired.cells);
});

test('A zero is distinguishable from an empty sample, including in saved views',()=>{
  assert.deepEqual(chartRow(2016,'hit').map(r=>r.share),[0,null]);
  assert.deepEqual(chartRow(2024,'extended').map(r=>r.found),[970,24]);
  for(const year of years){
    for(const m of markets){
      const row=annual(m,year);
      if(row)assert.ok(row.heading<=row.hit&&row.hit<=row.extended&&row.extended<=row.read);
    }
    for(const rule of rules){
      const query=new URLSearchParams('preserve=1');
      sync(query,{year,rule});
      assert.deepEqual(view(query),{year,rule});
      assert.equal(query.get('preserve'),'1');
    }
  }
  assert.deepEqual(view(new URLSearchParams('year=2025.0&rule=toString')),{year:2024,rule:'hit'});
});

test('The screen, official example and method are reachable in both editions',()=>{
  for(const lang of ['en','zh']){
    assert.equal(topic('rdScreen',lang).href,'rd-screen.html#'+lang);
    assert.ok(topic('screenMethods',lang).href.endsWith(lang==='zh'?'rd-screen.zh-CN.md':'rd-screen.md'));
    assert.ok(findTopics('12474',lang).some(r=>r.key==='rdScreen'));
    for(const r of rules)assert.ok(copy[lang].notes[r]&&copy[lang].terms[r]);
    assert.equal(copy[lang].columns.length,6);
  }
});
