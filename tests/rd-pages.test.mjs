import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {review} from '../docs/rd-pages-data.mjs';
import {copy} from '../docs/rd-screen-copy.mjs';
import {coverage} from '../docs/rd-screen-data.mjs';

const receipt=JSON.parse(readFileSync(new URL('../artifacts/studies/rd-pages.json',import.meta.url),'utf8'));
const sum=values=>values.reduce((a,b)=>a+b,0);

test('Published page check uses the sealed aggregate and no transcription or individual evidence',()=>{
  const {grids,ocr:{digest,...ocr}}=receipt;
  assert.deepEqual(review,{outcomes:grids.outcomes,strata:grids.strata,ocr});
  assert.doesNotMatch(JSON.stringify(review),/digest|[0-9a-f]{64}|\.pdf|sha256|"(?:text|row|code)"/i);
  assert.equal(sum(Object.values(grids.pages)),coverage.draw[1]);
  assert.equal(grids.pages.found,26);
  assert.equal(grids.pages.failed,0);
  assert.equal(ocr.documents,coverage.failures[1]);
  assert.equal(sum(Object.values(ocr.pages)),1259);
  assert.ok(ocr.thin<=ocr.pages.ok && ocr.literal<=ocr.original && ocr.original<=ocr.any_text);
});

test('Six strata reconcile with both counts. The rates use population weights',()=>{
  const {outcomes, strata}=review;
  assert.equal(Object.keys(strata).length,6);
  assert.equal(outcomes.selected.reports+outcomes.other.reports,coverage.draw[0]);
  for(const [i,o] of [outcomes.other,outcomes.selected].entries()){
    const rows=Object.entries(strata).filter(([k])=>k.endsWith('-'+i)).map(([,v])=>v);
    for(const [j,k] of ['reports','witness','uncertain','new_format'].entries()){
      assert.equal(sum(rows.map(r=>r[j])),o[k]);
    }
    assert.equal(o.failed,0);
    assert.ok(o.same<=o.witness&&o.witness+o.uncertain<=o.reports);
  }
  assert.equal(outcomes.selected.same,11);
  assert.equal(outcomes.other.witness,8);
  assert.deepEqual(strata['SH-recent-0'],[12,4,0,1]);
  const [n,k]=strata['SZ-recent-1'];
  const [total,hit]=strata['SH-recent-1'];
  const actual=(hit+5240*k/n)/(total+5240);
  assert.equal(+actual.toFixed(8),outcomes.grid_given_selected[0]);
  assert.notEqual(+actual.toFixed(8),+(11/21).toFixed(8));
  for(const rate of ['grid_given_selected','selected_given_grid']){
    const [estimate,lo,hi]=outcomes[rate];
    assert.ok(0<=lo&&lo<=estimate&&estimate<=hi&&hi<=1);
  }
});

test('Both editions separate the original screen from the image and review exercises',()=>{
  for(const [l,t] of Object.entries(copy)){
    assert.equal(t.matrix.length,4);
    assert.equal(t.splitColumns.length,4);
    assert.equal(t.screened.length,2);
    assert.match(t.meaning(2,10,8),l==='en'?/Human review/i:/人工/);
    assert.match(t.second(69,'15,210',11),/15,210/);
    assert.match(t.recent(12,4,1),/12/);
    assert.match(t.image(6,'1,259',100,1,1,1,1),/1,259/);
  }
});
