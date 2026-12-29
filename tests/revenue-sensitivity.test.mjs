import test from 'node:test';
import assert from 'node:assert/strict';
import {pairStudy} from '../docs/revenue-pairs.mjs';
import {continuations as c} from '../docs/revenue-continuations.mjs';
import {screens,size,alternatives,bounds} from '../docs/revenue-sensitivity.mjs';
import {periods} from '../docs/revenue-periods.mjs';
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
  for(const pages of ['','pages=joined','pages=explicit','pages=annual']) {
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
    assert.ok(t.atDate&&t.rule&&t.joinMethods&&t.periodMethods);
    assert.ok(t.result(779,31,263,12,'3.98%').includes('263'));
    for(const {pass} of alternatives)assert.ok(t.options[pass]);
    assert.ok(findTopics('885',lang).some(t=>t.href===topic('periodMethods',lang).href));
    assert.equal(topic('revenueGap',lang).href,'reading.html?compare=000789&pages=annual#'+lang);
    assert.ok(findTopics('885',lang).some(t=>t.href===topic('revenueGap',lang).href));
  }
});

test('Keep the 29 earlier readings, 38 new readings and every incomplete pair',()=>{
  const {sides,initial,controls,additional}=periods;
  assert.deepEqual(sides,[41,23,22]);
  assert.deepEqual(initial.row,[16,1,2]);
  assert.deepEqual(initial.year_labels,[1,0,12]);
  assert.deepEqual(initial.split,[0,2,8]);
  assert.deepEqual(sides,sides.map((_,i)=>size(Object.values(initial).map(g=>g[i]))));
  assert.equal(size(sides),pairStudy.single-size(view('pages=joined').stages.numeric));
  assert.equal(controls.agree+controls.unresolved,29);
  assert.equal(controls.agree,28);
  assert.equal(additional.agree,38);
  assert.equal(additional.agree,additional.years+additional.repeated+additional.relative);
  assert.equal(29+additional.agree,2*sides[2]+sides[1]);
  assert.equal(additional.unresolved,sides[0]*2+sides[1]);
  assert.deepEqual(periods.years.baseline.numeric,[4,0,0]);
  assert.deepEqual(periods.repeated.baseline.numeric,[6,0,0]);
  assert.deepEqual(periods.relative.baseline.numeric,[11,0,1]);
});

test('Bounds apply to every single-version pair before imposing date and receipt checks',()=>{
  assert.equal(pairStudy.single,949);
  assert.deepEqual(alternatives.map(x=>x.pass),['first','joined','explicit','annual']);
  const totals=[[779,31,263,12],[863,36,286,14],[873,36,288,14],[885,37,297,15]];
  for(const [i,choice] of alternatives.entries()) {
    const {pass,bounds:b,stages:s}=choice;
    const [n,d,k,l]=totals[i];
    assert.deepEqual(s.numeric,[n-d,0,d]);
    assert.deepEqual(s.screened,[k-l,0,l]);
    assert.deepEqual(b,{read:n,observed:d/n,unknown:949-n,low:d/949,high:(d+949-n)/949});
    assert.ok(b.low<=b.observed&&b.observed<=b.high&&b.high<=.25);
    const dated=view('record=dated&pages='+pass);
    assert.deepEqual(dated.bounds,b);
    assert.deepEqual(dated.stages.screened,[k-l,0,l+2]);
  }
  assert.deepEqual(view('pages=annual&record=dated').stages.retrieved,[270,0,16]);
  assert.throws(()=>bounds([950,0,0]));
  assert.throws(()=>bounds([0,0,0]));
});
