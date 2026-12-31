import assert from 'node:assert/strict';
import {test} from 'node:test';
import {firms,inventory,original} from '../docs/inventory-model.mjs';
import {inventoryResults} from '../docs/inventory-results.mjs';
import {endpoint,intervals,ticks} from '../docs/inventory-timing.mjs';
import {copy} from '../docs/inventory-copy.mjs';
import {topic,findTopics} from '../docs/library.mjs';

test('All forty intervals use actual dates on one scale, including the next calendar year',()=>{
  assert.deepEqual(Object.keys(inventoryResults),firms);
  const urls=new Set(),gaps=[];
  for(const id of firms){
    assert.equal(inventoryResults[id].unit,inventory[id].unit);
    for(const [i,{row,report,start,stop,year}] of intervals(id).entries()){
      assert.equal(year,2018+i);
      assert.ok(0<start && start<stop && stop<=ticks.at(-1));
      assert.equal(stop-start,row.lead);
      assert.equal(row.match,true);
      assert.deepEqual([row.sales,row.cost,row.stock],[report.sales,report.cost,report.stock]);
      assert.equal(Number(row.dated.slice(0,4)),year+Number(id==='xiaomi'));
      if(id==='electron'){
        assert.equal(row.finished+row.work+row.materials,row.stock);
        for(const k of ['finished','work','materials'])assert.equal(row[k],report.components[k]);
      }
      assert.notEqual(row.url,report.url);
      assert.equal(Boolean(row.policyPage),Boolean(report.note));
      if(row.policyPage){
        assert.equal(row.policyPage,{nintendo:14,advantest:11,electron:16,lenovo:24}[id]);
        for(const lang of ['en','zh'])assert.ok(copy[lang].policyPages[id]);
      }
      assert.equal(new URL(row.url).protocol,'https:');
      for(const key of ['incomePage','inventoryPage','datePage']){
        assert.equal(new URL(original(row,key)).hash,'#page='+row[key]);
        assert.ok(Number.isInteger(row[key]) && row[key]>0);
      }
      urls.add(row.url);
      gaps.push(row.lead);
    }
  }
  assert.equal(urls.size,40);
  gaps.sort((a,b)=>a-b);
  assert.deepEqual([gaps[0],(gaps[19]+gaps[20])/2,gaps.at(-1)],[8,47.5,64]);
  assert.equal(intervals('xiaomi')[3].row.dated,'2022-03-22');
  assert.equal(intervals('lenovo')[5].row.url,'https://www1.hkexnews.hk/listedco/listconews/sehk/2023/0524/2023052400219.pdf');
});

test('Both sides of each assignment come from releases. The accounting mask changes only outcome coverage',()=>{
  const count={build:[0,0,0],other:[0,0,0]};
  for(const id of firms){
    const rows=inventoryResults[id].rows;
    for(const [i,row] of rows.entries()){
      if(i===0||i===7){
        assert.equal(row.group,undefined);
        assert.equal(row.outcome,undefined);
        continue;
      }
      const prev=rows[i-1];
      assert.equal(row.outcome,row.releaseOutcome);
      const up=row.stock>prev.stock;
      const longer=BigInt(row.stock)*BigInt(prev.cost)>BigInt(prev.stock)*BigInt(row.cost);
      assert.equal(row.group,up?(longer?'both':'amount'):(longer?'days':'neither'));
      assert.equal(row.group,row.annualGroup);
      const c=count[up&&longer?'build':'other'];
      c[0]++;
      if(row.phase==='paired'){
        assert.equal(row.outcome,inventory[id].rows[i].outcome);
        const next=rows[i+1];
        const held=BigInt(next.cost)*BigInt(row.sales)<=BigInt(row.cost)*BigInt(next.sales);
        assert.equal(row.releaseOutcome,next.sales>row.sales?(held?'both':'sales'):(held?'margin':'neither'));
        c[1]++;
        c[2]+=Number(row.outcome==='both');
      }else{
        assert.equal(row.phase,'policy');
        assert.equal(row.outcome,undefined);
      }
    }
  }
  assert.deepEqual(count,{build:[15,15,8],other:[15,12,4]});
});

test('The first and last release are readable without expanding the six scored closes',()=>{
  assert.deepEqual(['2018','2025','2024','02018','2026',null,'__proto__'].map(endpoint),[2018,2025,null,null,null,null,null]);
  for(const lang of ['en','zh']){
    const method=topic('inventoryResultsMethods',lang);
    assert.ok(method.href.endsWith('inventory-results'+(lang==='zh'?'.zh-CN':'')+'.md'));
    assert.ok(findTopics('决算短信',lang).some(r=>r.href===method.href));
    for(const key of ['timingTitle','timingIntro','timingBound','timingScale','timingLimit','endpoints','translation','unscored']){
      assert.ok(copy[lang][key]);
    }
  }
});
