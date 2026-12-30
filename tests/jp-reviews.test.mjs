import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {japan} from '../docs/jp-evidence.mjs';
import {reviews} from '../docs/jp-reviews-data.mjs';
import {samples,total,years,places,methods,priority,distribution,ties,view,sync,mean,difference} from '../docs/jp-reviews-model.mjs';
import {copy} from '../docs/jp-reviews-copy.mjs';
import {topic,findTopics} from '../docs/library.mjs';

const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,a+' vs '+b);
test('March eligibility reconciles with the filing clock and the sealed anonymous module',()=>{
  const pins=JSON.parse(readFileSync(new URL('../artifacts/studies/japan-reviews.json',import.meta.url)));
  assert.equal(createHash('sha256').update(readFileSync(new URL('../docs/jp-reviews-data.mjs',import.meta.url))).digest('hex'),pins.chart);
  assert.equal(japan.links.ambiguous,pins.ambiguity.links);
  assert.equal(pins.ambiguity.possible,0);
  assert.equal(pins.ambiguity.distinct_dates,2);
  assert.equal(pins.ambiguity.null_start,0);
  assert.deepEqual(years,[2021,2022,2023,2024,2025]);
  for(const r of reviews){
    const old=japan.fiscal.find(q=>q.year===r.year);
    assert.equal(r.march,old.march);
    assert.equal(r.march-r.late,old.march3);
    assert.equal(r.eligible,r.march-r.late-r.no_prior-r.already);
    assert.equal(r.forecasts.length,r.year>=2021?2:0);
    for(const [n,k] of Object.values(r.counts))assert.ok(n>=k&&k<=r.events&&n<=r.eligible);
    assert.ok(!('members' in r));
  }
  assert.equal(total(samples,r=>r.eligible),9935);
  assert.equal(total(samples,places),990);
  assert.equal(total(samples,r=>r.events),1002);
  assert.equal(total(samples,r=>r.counts.shift[0]),55);
});

test('Rebuild both training cutoffs and the constant and history scores from past margins',()=>{
  for(const gap of [0,1])for(const row of samples){
    const earlier=reviews.filter(r=>r.year<row.year-gap);
    const entry=row.forecasts[gap],models=entry.models;
    assert.equal(entry.trained,total(earlier,r=>r.eligible));
    assert.ok(!('signatures' in entry));
    const prior=priority(row.year,gap);
    assert.equal(prior.order,1);
    const [n,k]=row.counts.history;
    const loss=(a,b,p)=>b*(1-p)**2+(a-b)*p**2;
    const pool=(total(earlier,r=>r.events)+1)/(entry.trained+2);
    close(models.constant.loss,loss(row.eligible,row.events,pool)/row.eligible);
    close(models.constant.precision,100*row.events/row.eligible);
    close(models.history.loss,(loss(n,k,prior.rates[1])+loss(row.eligible-n,row.events-k,prior.rates[0]))/row.eligible);
    assert.equal(models.history.replaced,0);
    for(const method of methods){
      const r=models[method];
      close(r.precision*places(row)/100,r.recall*row.events/100);
      assert.ok(r.replaced>=0&&r.replaced<=100&&r.loss>=0&&r.loss<=1);
    }
  }
  close(mean().history.precision,14.61131141);
  close(difference(mean()),0.06008937);
  assert.ok(difference(mean(0,2025))<0&&difference(mean(1))<0);
  assert.equal(samples.filter(r=>difference(r.forecasts[0].models)>0).length,1);
  assert.ok(mean().history.loss<mean().both.loss);
});

test('Count every draw without replacement, including a second tie block in 2025',()=>{
  const cases=distribution(5,2,2,1);
  assert.deepEqual(cases.prob,[.3,.6,.1]);
  assert.deepEqual([cases.low,cases.high],[1,3]);
  assert.deepEqual(distribution(0,0,0).prob,[1]);
  assert.throws(()=>distribution(5,1,6));
  for(const [i,r] of samples.entries())for(const gap of [0,1]){
    const block=ties(r,gap);
    close(total(block.prob,p=>p),1);
    close(block.prob.reduce((s,p,i)=>s+p*(block.low+i),0),block.expected);
    assert.deepEqual([block.low,block.high],[[12,27],[33,38],[0,38],[11,40],[19,24]][i]);
    assert.equal(block.first,i===4?19:0);
    if(i===2)close(block.prob[28],0.15696813194858641);
  }
});

test('No fictitious preselected zero text, all chart states are linkable',()=>{
  for(const language of ['zh','en']){
    const t=copy[language];
    assert.doesNotMatch(t.example(2023,'272','201','38','0','201'),/accounted for 0|另有 0 份/);
    assert.match(t.example(2025,'1,859','5','154','19','205'),/19/);
    assert.equal(t.methodsList.length,methods.length);
    assert.ok(findTopics('EDINET',language).some(x=>x.key==='japanReview'));
    assert.ok(topic('japanReviewMethods',language).href.endsWith(language==='en'?'jp-reviews.md':'jp-reviews.zh-CN.md'));
  }
  for(const year of years)for(const gap of [0,1]){
    const query=sync(new URLSearchParams('keep=yes'),{year,gap});
    assert.equal(query.get('keep'),'yes');
    assert.deepEqual(view(query),{year,gap});
  }
  assert.deepEqual(view(new URLSearchParams('year=2022.1&gap=true')),{year:2023,gap:0});
});
