import test from 'node:test';
import assert from 'node:assert/strict';
import {pairStudy} from '../docs/revenue-pairs.mjs';
import {continuations as c} from '../docs/revenue-continuations.mjs';
import {screens,size} from '../docs/revenue-sensitivity.mjs';
import {findTopics,topic} from '../docs/library.mjs';
import {pairText} from '../docs/reading-copy.mjs';

const view=search=>screens(new URLSearchParams(search));

test('A second PDF engine does not overwrite the first pass',()=>{
  assert.deepEqual(c.original.baseline,pairStudy.stages);
  assert.deepEqual(c.original.checked,c.original.baseline);
  assert.equal(c.original.eligible,779);
  assert.equal(c.original.conflicts,4);
  assert.equal(c.original.without_conflict,4);
  assert.equal(size(Object.values(c.single)),1662);
  assert.equal(size(Object.values(c.split)),102);
  assert.equal(c.split.agree,93);
  assert.deepEqual(view('').stages,pairStudy.stages);
  assert.deepEqual(view('pages=on&record=later').stages,pairStudy.stages);
});

test('Restricting reference dates never rewrites a filed amount',()=>{
  for(const pages of ['','pages=joined']) {
    const first=view(pages),second=view(pages+'&record=dated');
    for(const key of ['numeric','currency','issuer','stable'])
      assert.deepEqual(first.stages[key],second.stages[key]);
    for(const stages of [first.stages,second.stages]) {
      for(const [index,row] of Object.values(stages).entries()) {
        assert.equal(row.length,3);
        assert.ok(row.every((n,i)=>Number.isSafeInteger(n)&&n>=0&&(!index||n<=Object.values(stages)[index-1][i])));
      }
    }
  }
  assert.deepEqual(view('record=dated').stages.screened,[251,0,14]);
  assert.deepEqual(view('record=dated').stages.retrieved,[240,0,13]);
});

test('The inspected pairs and the remaining cases stay separate',()=>{
  const extended=view('pages=joined');
  assert.equal(c.inspected.eligible,5);
  assert.equal(c.remaining.eligible,89);
  assert.deepEqual(extended.stages.numeric,[827,0,36]);
  assert.deepEqual(extended.stages.screened,[272,0,14]);
  assert.deepEqual(extended.stages.retrieved,[260,0,13]);
  assert.deepEqual(view('pages=joined&record=dated').stages.screened,[272,0,16]);
  assert.deepEqual(view('pages=joined&record=dated').stages.retrieved,[260,0,15]);
  assert.equal(c.remaining.conflicts,1);
  assert.deepEqual(c.remaining.checked.numeric,[75,0,4]);
  assert.equal(extended.seen,5);
  assert.equal(extended.seenChanges,1);
  assert.equal(extended.added,size(extended.stages.numeric)-779);
  assert.equal(extended.different,extended.stages.numeric[2]-31);
  assert.deepEqual(view('').stages,pairStudy.stages);
  for(const lang of ['zh','en']) {
    assert.ok(findTopics('PDFBox',lang).some(t=>t.href===topic('joinMethods',lang).href));
    const t=pairText[lang];
    assert.ok(t.atDate&&t.join&&t.rule&&t.joinMethods);
    assert.ok(t.result(779,31,263,12).includes('263'));
  }
});
