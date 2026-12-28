import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pairs,years,source,choice,discussionLink} from '../docs/discussion-pages.mjs';
import {comparisons} from '../docs/discussion-data.mjs';
import {findTopics,topic} from '../docs/library.mjs';
import {text} from '../docs/discussion-copy.mjs';

test('Original files, adjacent pairs and comparable pairs have distinct denominators',()=>{
  for(const [sample,totals] of [['audit',[174,0,0,135,28,11]],['archive',[11457,3331,8,6311,1402,405]]]) {
    const {total,years:entries}=comparisons[sample];
    const keys=['files','noPrior','repeated','measured','changed','failed'];
    assert.deepEqual(Object.keys(entries).map(Number),years);
    assert.deepEqual(keys.map(k=>total[k]),totals);
    for(const k of keys.concat(['increased','decreased'])) {
      // The chart uses the later year. All 56 earlier files have no previous year.
      const earlier=sample==='archive' && ['files','noPrior'].includes(k) ? 44+4*3 : 0;
      assert.equal(years.reduce((n,y)=>n+entries[y][k],earlier),total[k]);
    }
    for(const row of [total,...Object.values(entries)]) {
      assert.equal(row.files-row.noPrior-row.repeated,row.measured+row.changed+row.failed);
      assert.equal(row.increased+row.decreased,row.measured);
      if(row.measured) {
        for(const k of ['raw','masked','rank']) assert.ok(row[k]>0 && row[k]<=1);
      } else {
        assert.equal(row,entries[2021]);
        for(const k of ['raw','masked','rank','characters']) assert.equal(row[k],null);
      }
    }
  }
  const {total,years:annual}=comparisons.audit;
  assert.deepEqual([total.decreased,total.increased],[40,95]);
  assert.deepEqual(['raw','masked','rank'].map(k=>total[k].toFixed(3)),['0.632','0.639','0.995']);
  assert.deepEqual([annual[2021].changed,annual[2021].failed],[28,2]);
  assert.equal(comparisons.archive.years[2021].changed,1402);
});

test('The visual check retains failed matches and the two changes of section type',()=>{
  for(const y of years) assert.equal(pairs.filter(r=>r.year===y).length,3);
  assert.deepEqual(['candidate','different_section','current_missing'].map(s=>
    pairs.filter(r=>r.status===s).length),[14,2,2]);
  const docs=pairs.flatMap(r=>r.sides);
  assert.equal(new Set(docs.map(r=>r.id)).size,36);
  assert.equal(docs.filter(d=>d.kind==='visual').length,3);
  for(const r of pairs) {
    assert.equal(r.sides.length,2);
    assert.equal(r.sides[0].kind===r.sides[1].kind && r.sides[1].kind!=='visual',r.status==='candidate');
    r.sides.forEach((d,i)=>{
      assert.ok(0<d.start && d.start<d.stop);
      assert.equal(Number(d.date.slice(0,4)),r.year+i);
      for(const page of [d.start,d.stop]) {
        const u=new URL(source(d,page));
        assert.equal(u.origin,'https://static.cninfo.com.cn');
        assert.equal(u.pathname,'/finalpage/'+d.date+'/'+d.id);
        assert.equal(u.hash,'#page='+page);
      }
    });
  }
  const pages=code=>pairs.find(r=>r.code===code).sides.map(d=>[d.start,d.stop]);
  assert.deepEqual(pages('002736'),[[27,55],[32,63]]);
  assert.deepEqual(pages('601998'),[[23,101],[23,100]]);
});

test('Case links preserve leading zeros and sample choice, and reject unknown selectors',()=>{
  for(const pair of pairs) for(const sample of ['audit','archive']) {
    const href=discussionLink({pair,sample},'zh');
    const url=new URL(href,'https://example.org');
    url.searchParams.set('year',pair.year-1);
    assert.deepEqual(choice(url.searchParams),{pair,sample,year:pair.year});
  }
  const fallback=choice(new URLSearchParams('sample=bad&year=2019&code=bogus'));
  assert.equal(fallback.year,2024);
  assert.equal(fallback.sample,'audit');
  assert.equal(choice(new URLSearchParams('year=2021')).pair.code,'601998');
});

test('Search, missing comparisons and source headings in both languages',()=>{
  for(const lang of ['en','zh']) {
    const t=text[lang];
    assert.ok(t.loss(0,0) && t.empty && t.shift);
    assert.doesNotMatch(t.loss(0,'1'),/0|undefined|NaN/);
    assert.equal(topic('discussion',lang).href,'discussion.html#'+lang);
    for(const pair of pairs) {
      if(pair.status==='current_missing') assert.ok(t.notes[pair.code]);
      for(const d of pair.sides) assert.equal(t.headings[d.kind].length,2);
      for(const q of [pair.code,pair[lang]]) {
        assert.ok(findTopics(q,lang).some(hit=>hit.href===discussionLink({pair},lang)));
      }
    }
  }
});
