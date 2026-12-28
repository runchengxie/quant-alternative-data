import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {counts} from '../docs/statement-counts.mjs';
import {example,reports,difference,sourceLink,articleLink,money,groups,sample,same,table,beforeTable,followUp} from '../docs/reading-model.mjs';
import {findTopics} from '../docs/library.mjs';
import {copy} from '../docs/reading-copy.mjs';

test('Only same-field readings enter the 243-case numerator',()=>{
  assert.deepEqual(groups.map(g=>g[1]),[179,13,4,43,4]);
  assert.equal(same,196);
  assert.equal(counts.parts.checked,counts.revenue.total_visual+counts.revenue.total_java);
  assert.equal(counts.parts.checked,groups[2][1]+groups[3][1]);
  assert.equal(sample,243);
  assert.equal(counts.revenue.total_visual,2);
  assert.equal(counts.revenue.different_date,1);
  assert.equal(counts.revenue.no_heading,3);
  assert.ok(!/https?|sha256|fingerprint|[0-9a-f]{40}/.test(readFileSync('docs/statement-counts.mjs','utf8')));
});

test('Totals, group columns and expense signs agree with the original units',()=>{
  const [dongfang,western,eastern]=reports;
  assert.equal(example('bogus'),dongfang);
  assert.equal(difference(dongfang),110239998212);
  assert.equal(difference(dongfang),dongfang.entries[2]+dongfang.entries[3]);
  assert.equal(difference(western),304341270074);
  assert.equal(difference(eastern),-34300000000);
  assert.equal(money(eastern.entries[1],eastern.scale,'en'),'(343)');
  assert.equal(money(western.entries[0],western.scale,'zh'),'6,712,047,091.34');
  assert.deepEqual(reports.map(sourceLink),[
    'https://static.cninfo.com.cn/finalpage/2025-04-30/1223414665.PDF#page=94',
    'https://static.cninfo.com.cn/finalpage/2025-04-24/1223244113.PDF#page=141',
    'https://static.cninfo.com.cn/finalpage/2025-03-29/1222948804.PDF#page=123',
    'https://static.cninfo.com.cn/finalpage/2025-02-28/1222663037.PDF#page=72',
    'https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF#page=91'
  ]);
});

test('A caption conflict stays open when the printed lines reconcile',()=>{
  const doc=example('000090');
  assert.equal(difference(doc),114023794485);
  assert.equal(difference(doc),doc.entries[2]);
  assert.equal(sourceLink({...doc,page:doc.notePage}),'https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF#page=177');
  for(const lang of ['en','zh']) assert.ok(copy[lang].topics[doc.code].label);
  assert.equal(counts.followUp.fields.ocf_net.caption,1);
});

test('Page readings move only previously open cells on the same 70 filings',()=>{
  assert.deepEqual(followUp,{documents:28,total:109,same:75,scope:33,caption:1});
  assert.deepEqual(beforeTable.map(r=>r[5]),[26,5,26,24,28]);
  assert.deepEqual(table.map(r=>r[5]),[7,5,7,7,8]);
  for(const [i,[key,java,visual,opposite,missing,open]] of table.entries()){
    const check=counts.followUp.fields[key];
    assert.equal(open,check.scope+check.caption);
    assert.deepEqual(beforeTable[i],[key,java,visual-check.same,opposite,missing,open+check.same]);
  }
});

test('Separate originals keep a blank operating revenue line distinct from zero',()=>{
  const now=example('600816'),then=example('600816','2023');
  assert.equal(now.year,2024);
  assert.equal(then.year,2023);
  assert.equal(example('600816','2022'),now);
  assert.equal(example('600115','2023'),reports[2]);
  assert.equal(sourceLink(then),'https://static.cninfo.com.cn/finalpage/2024-04-25/1219800752.PDF#page=77');
  assert.equal(now.entries[0],now.entries[1]+now.entries[2]+now.entries[3]);
  assert.equal(then.entries[0],then.entries[2]+then.entries[3]);
  assert.equal(difference(now),468468468);
  assert.equal(then.entries[1],null);
  assert.equal(difference(then),null);
  for(const lang of ['zh','en']) {
    assert.equal(money(null,0,lang),copy[lang].blank);
    assert.equal(money(0,0,lang),'0.00');
    assert.equal(articleLink(now.code,lang,2023),'reading.html?code=600816&year=2023#'+lang);
    assert.ok(copy[lang].topics[now.code].notes[then.year]);
    assert.ok(copy[lang].topics[now.code].notes[now.year]);
  }
});

test('Each statement field retains 70 prior failures including unavailable references',()=>{
  assert.equal(counts.statements,70);
  for(const [, ...values] of table) {
    assert.equal(values.reduce((a,b)=>a+b),70);
    assert.ok(values.every(v=>Number.isInteger(v)&&v>=0));
  }
  assert.deepEqual(table[1],['rd_expenses',13,10,8,34,5]);
  assert.deepEqual(table.map(r=>r[1]),[44,13,44,46,42]);
});

for(const lang of ['zh','en']) {
  test('Reading guide search and labels · '+lang,()=>{
    const t=copy[lang];
    assert.ok(t.countTitle(same,sample).includes('196'));
    assert.equal(t.columns.length,table[0].length);
    assert.equal(t.legend.length,groups.length);
    assert.equal(t.details.length,groups.length);
    for (const [field] of table) assert.ok(t.fields[field]);
    for (const r of reports) {
      const u=articleLink(r.code,lang);
      assert.equal(example(r.code),r);
      assert.equal(t.topics[r.code].labels.length,r.entries.length);
      for (const name of [r.zh,r.en,r.code]) assert.ok(findTopics(name,lang).some(m=>m.href===u));
    }
  });
}
