import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {counts} from '../docs/statement-counts.mjs';
import {example,reports,difference,sourceLink,articleLink,money,groups,sample,same,table} from '../docs/reading-model.mjs';
import {findTopics} from '../docs/library.mjs';
import {copy} from '../docs/reading-copy.mjs';

test('Only same-field readings enter the 243-case numerator',()=>{
  assert.deepEqual(groups.map(g=>g[1]),[179,13,47,4]);
  assert.equal(same,192);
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
    'https://static.cninfo.com.cn/finalpage/2025-03-29/1222948804.PDF#page=123'
  ]);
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
    assert.ok(t.countTitle(same,sample).includes('192'));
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
