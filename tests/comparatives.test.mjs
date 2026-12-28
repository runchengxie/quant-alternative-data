import {test} from 'node:test';
import assert from 'node:assert/strict';
import {comparisons,comparison,change,compareLink} from '../docs/comparatives.mjs';
import {copy} from '../docs/reading-copy.mjs';
import {sourceLink} from '../docs/reading-model.mjs';
import {findTopics} from '../docs/library.mjs';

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
