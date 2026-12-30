import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {korea} from '../docs/kr-evidence.mjs';
import {annual} from '../docs/kr-annual-data.mjs';
import {screens,fields,selectedRule,outcomes,support} from '../docs/kr-annual.mjs';
import {findTopics} from '../docs/library.mjs';
import {copy} from '../docs/kr-copy.mjs';

const read=file=>readFileSync(new URL('../'+file,import.meta.url));
const sum=(rows,fn)=>rows.reduce((a,r)=>a+fn(r),0);
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,[a,b].join(' vs '));

test('Each annual export has exactly one coverage count for every eligible firm and field',()=>{
  const pins=JSON.parse(read('artifacts/studies/korea-annual.json'));
  assert.equal(createHash('sha256').update(read('docs/kr-annual-data.mjs')).digest('hex'),pins.chart);
  assert.equal(annual.years.length,10);
  assert.equal(sum(annual.years,r=>r.eligible),16290);
  assert.equal(sum(annual.years,r=>r.mixed),5525);
  assert.equal(sum(annual.years,r=>r.implicit),0);
  for(const r of annual.years){
    const original=korea.coverage[r.year];
    assert.equal(original.implicit,r.mixed+r.implicit);
    assert.equal(r.broad,original.broad);
    assert.equal(r.eligible,original.status.ok);
    assert.equal(r.labels.blank+r.labels.other,0);
    assert.equal(r.early,r.year===2022?6:0);
    assert.equal(r.uniformEligible-r.eligible,r.year===2022?2:0);
    assert.equal(r.patterns.length,8);
    assert.equal(sum(r.patterns,x=>x),r.eligible);
    assert.equal(r.patterns[r.year<2023?0:3],r.eligible);
    assert.equal(r.strictEligible,r.year<2023?r.eligible:0);
    for(const [i,field] of fields.entries()){
      const x=r.fields[field];
      assert.equal(x.implicit+x.mixed+x.explicit,r.eligible);
      assert.equal(x.implicit+x.mixed,r.patterns.reduce((a,n,k)=>a+(k&(1<<i)?n:0),0));
      assert.equal(support(r.year,field),r.year>=2023&&i<2?'file':'line');
    }
  }
});

test('The original estimates are unchanged. The explicit rule loses the 2022 outcomes first',()=>{
  for(const [i,r] of annual.archive.entries()){
    for(const [k,v] of Object.entries(r))near(v,korea.name[i][k]);
    if(r.year<2022)assert.deepEqual(annual.strict[i],r);
    if(r.year===2022)assert.deepEqual(annual.strict[i],{year:2022,formed:1609,scored:0});
    if(r.year>2022)assert.deepEqual(annual.strict[i],{year:r.year,formed:0,scored:0});
    assert.equal(annual.uniform[i].scored-r.scored,[2021,2022].includes(r.year)?2:0);
  }
  for(const rule of screens)for(const row of annual[rule]){
    if(!row.base)continue;
    assert.equal(row.train,sum(annual[rule].filter(v=>v.year<row.year),v=>v.scored));
    if(row.late_base)assert.equal(row.late_train,sum(annual[rule].filter(v=>v.year+1<row.year),v=>v.scored));
  }
});

test('Never average three missing tests as zero and never suppress the 1,609 forecasts',()=>{
  const strict=outcomes('strict');
  assert.deepEqual(strict.slice(3,6).map(r=>r.gain),[null,null,null]);
  assert.deepEqual(strict.map(r=>r.formed),[1429,1501,1546,1609,0,0,6085]);
  for(const [k,n,paired,g] of [['strict',3,4089,.347223145871914],['archive',6,8606,.47261604343417],['uniform',6,8610,.47290612982385]]){
    const rows=outcomes(k);
    const summary=rows.at(-1);
    assert.equal(rows.length,7);
    assert.equal(summary.tests,n);
    assert.equal(summary.scored,paired);
    near(summary.gain,g);
    assert.equal(rows.slice(0,-1).filter(r=>r.gain>0&&r.gain<=.8).length,n);
  }
});

test('The report label rule is separate from name matching in both languages',()=>{
  for(const rule of screens)assert.equal(selectedRule(new URLSearchParams({labels:rule,match:'code'})),rule);
  assert.equal(selectedRule(new URLSearchParams('labels=other')),'strict');
  for(const lang of ['en','zh']){
    const result=findTopics(lang==='en'?'annual label':'年报类型',lang);
    for(const name of ['korea','koreaAnnualMethods'])assert.ok(result.find(r=>r.key===name));
    for(const rule of screens)assert.ok(copy[lang].policies[rule]&&copy[lang].definitions[rule]);
  }
});
