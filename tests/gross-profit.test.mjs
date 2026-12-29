import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {development,evaluation} from '../docs/gross-results.mjs';
import * as impact from '../docs/gross-impact.mjs';
import {comparisons,choose,openStudy,summary,sync,ticks,limits} from '../docs/gross-model.mjs';
import {copy} from '../docs/gross-copy.mjs';
import {findTopics,topic} from '../docs/library.mjs';

const snapshots={development,evaluation};
const known={
  evaluation:[714,212,125,-0.089561,'244de74db56a426769120fb44525f6aad3d3ad29bab0d076ea91518f989acaf8'],
  development:[235,72,44,-.01985,'0fa2b02584be4f82c45c7dbfc6a95e30754d133102c976e9f76baf021a0bbf95']
};
const sum=values=>values.reduce((x,y)=>x+y,0);
test('The later influence diagnostic keeps the full denominator and the original rank floor',()=>{
  const file=readFileSync(new URL('../docs/gross-impact.mjs',import.meta.url));
  assert.equal(createHash('sha256').update(file).digest('hex'),'f2fab49b8cea5cbac02e184c866395f7262e85ead092af61c69bcecedee9e6d0');
  for(const key of Object.keys(snapshots)){
    const data=impact[key], x=snapshots[key].estimates;
    assert.equal(data.n,x.total.n);
    assert.equal(data.large,Math.ceil(data.n/10));
    assert.ok(Math.abs(data.first+data.rest-x.total.gain)<.000002);
    assert.ok(data.share>=data.large/data.n*100&&data.share<=100);
    if(x.industry.rank)assert.equal(data.same_rank,x.industry.rank.counts[1]);
    else assert.equal(data.same_rank,null);
  }
});
const search=q=>new URLSearchParams(q);
for(const [part,data] of Object.entries(snapshots)){
  const [all,n,strict,diff,sha]=known[part];
  test('Released counts and estimates match the private double calculation · '+part,()=>{
    const lines=readFileSync(new URL('../docs/gross-results.mjs',import.meta.url),'utf8').trim().split('\n');
    const line=lines.find(s=>s.startsWith('export const '+part+' = '));
    assert.equal(createHash('sha256').update(line+'\n').digest('hex'),sha);
    assert.equal(data.n,all);
    assert.equal(sum(Object.values(data.readings)),all*2);
    assert.equal(data.exclusions.included,n);
    assert.equal(sum(Object.values(data.exclusions)),all);
    const x=data.estimates;
    assert.equal(x.total.gain,diff);
    assert.equal(x.strict.n,strict);
    assert.ok(Object.values(data.checks).every(v=>v>=strict && v<=n));
    assert.equal(sum(x.signs),n);
    assert.equal(x.positive.n,x.signs[0]);
    assert.equal(x.negative.n,x.signs[2]);
    assert.equal(x.total.n,x.main.n);
    assert.equal(x.total.n,x.fixed.n);
    assert.deepEqual(limits(data).map(r=>r.key),['java','assets','confirmation','currency','identity','listing','dates']);
    assert.equal(limits(data).at(-1).left,n);
    assert.ok(limits(data).every(r=>r.left>=n && r.excluded>=0));
    const hasPeers=x.industry.groups>=10 && x.industry.eligible>=50;
    assert.equal(Boolean(x.industry.rank),hasPeers);
    assert.equal(x.industry.equal_weight!==null,hasPeers);
    if(hasPeers)assert.equal(x.industry.rank.n,x.industry.eligible);
    for(const row of [...comparisons.map(key=>x[key]),x.positive,x.negative,x.industry.rank].filter(Boolean)){
      assert.ok(Math.abs(row.gain-row.total+row.main)<=.000001001);
      assert.equal(sum(row.counts),row.n);
      assert.ok(row.counts.every(i=>Number.isInteger(i)&&i>=0));
      assert.ok(row.n<=n);
    }
  });

  test('Switching the forecast target does not pool the two samples · '+part,()=>{
    const max=ticks(data);
    for(const test of comparisons){
      const state=choose(search('test='+test+'&sample='+part));
      assert.equal(state.test,test);
      assert.equal(state.sample,part);
      const {dataset,selected}=summary(state);
      assert.equal(dataset,data);
      assert.equal(selected,data.estimates[test]);
      assert.ok(max>=Math.abs(selected.gain));
      const params=search('from=home');
      sync(params,state);
      assert.equal(params.get('from'),'home');
      assert.deepEqual(choose(params),state);
      for(const lang of ['zh','en']){
        const url=new URL(openStudy(state,lang),'https://example.org/');
        assert.deepEqual(choose(url.searchParams),state);
        assert.equal(url.hash,'#'+lang);
        assert.ok(copy[lang].tests[test].every(label=>label.length>3));
      }
    }
  });
}

test('The original question and the evaluation group are the default',()=>{
  for(const q of ['','test=positive&sample=all','sample=constructor&test=__proto__','test=industry']){
    assert.deepEqual(choose(search(q)),{test:'total',sample:'evaluation'});
  }
  assert.equal(openStudy({sample:'evaluation',test:'total'},'en'),'gross-profit.html#en');
  for(const lang of ['zh','en']){
    for(const q of ['主营毛利','gross profit forecast'])assert.equal(findTopics(q,lang)[0].href,topic('gross',lang).href);
    assert.equal(findTopics('300152',lang)[0].href,topic('business',lang).href);
  }
});
