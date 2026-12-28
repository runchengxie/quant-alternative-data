import {test} from 'node:test';
import assert from 'node:assert/strict';
import {cashAccounts} from '../docs/cash-accounts.mjs';
import {findTopics,topic} from '../docs/library.mjs';
import {copy,groups} from '../docs/edition.mjs';
import {text} from '../docs/cash-copy.mjs';
import {annual,dates,formatAmount,staircase,signedTotal,sourceUrl,pageList,state,cashLink,names,companyYear} from '../docs/cash-model.mjs';

test('Annual reports never borrow a later comparative or another company',()=>{
  assert.equal(cashAccounts.length,24);
  assert.deepEqual(state(new URLSearchParams('company=unknown&year=2027')),{id:'lenovo',year:2023,changes:false});
  for(const id of names) {
    assert.deepEqual(dates(id),[2020,2021,2022,2023,2024,2025]);
    assert.deepEqual(dates(id,true),[2021,2022,2023,2024,2025]);
    assert.equal(annual(id,2020).change,null);
    assert.equal(annual(id,2026),undefined);
    assert.equal(state(new URLSearchParams({company:id})).year,companyYear[id]);
    for(const year of dates(id))for(const changes of [true,false]) {
      const url=new URL(cashLink(id,year,'zh',changes),'https://example.org/');
      assert.deepEqual(state(url.searchParams),{id,year,changes:changes&&year!==2020});
      const report=annual(id,year);
      if(year>2020)assert.deepEqual(report.change,report.amounts.map((v,j)=>v-annual(id,year-1).amounts[j]));
    }
  }
});

test('Each signed segment starts at the last balance, including crossings below zero',()=>{
  for(const row of cashAccounts){
    for(const amounts of [row.amounts,row.change].filter(Boolean)){
      const {bars,zero}=staircase(amounts);
      assert.ok(zero>=0&&zero<=100);
      for(const [i,b] of bars.entries()){
        assert.ok(b.left>=0&&b.right<=100&&b.left<=b.right);
        assert.equal(b.start,b.total?0:bars[i-1].end);
        assert.equal(b.end,b.start+amounts[i]);
        if(i<bars.length-1)assert.equal(b.end,amounts.slice(0,i+1).reduce((a,b)=>a+b));
      }
      assert.equal(bars.at(-2).end,bars.at(-1).end);
    }
  }
  assert.equal(staircase([0,0,0]).zero,50);
  assert.throws(()=>staircase([1,2,4]));
  assert.throws(()=>staircase([1,null,1]));
  assert.equal(signedTotal(annual('lenovo',2023).amounts),-228107);
  assert.equal(signedTotal(annual('tagen',2024).change),-548837518402);
  assert.equal(annual('nintendo',2025).change[1],-457690);
  assert.equal(annual('txn',2024).change[1],714);
});

test('Printed precision, fiscal year, page and currency remain legible at both scales',()=>{
  const tagen=annual('tagen',2024),lenovo=annual('lenovo',2023);
  assert.equal(formatAmount(tagen.amounts[5],'CNY','zh',true),'1,140,237,944.85');
  assert.equal(formatAmount(tagen.amounts[5],'CNY','en'),'1,140.2');
  assert.equal(formatAmount(signedTotal(lenovo.amounts),'USD_k','zh'),'−2.28');
  assert.equal(formatAmount(annual('nintendo',2025).amounts[1],'JPY_m','zh'),'−3,338.37');
  assert.equal(formatAmount(annual('txn',2025).amounts[5],'USD_m','en'),'7,153.0');
  assert.deepEqual(pageList(annual('tagen',2023)),[162,163]);
  assert.deepEqual(pageList(lenovo),[190,269]);
  assert.equal(sourceUrl(annual('nintendo',2025),59),'https://www.nintendo.co.jp/ir/pdf/2025/security_q2503.pdf#page=59');
  assert.ok(sourceUrl(annual('txn',2023),28).endsWith('txn-20231231.htm'));
});

test('Company search, research notes and methods cover every year in both languages',()=>{
  assert.ok(groups[0].includes('cashCases'));
  assert.ok(groups[2].includes('cashMethods'));
  for(const lang of ['en','zh']){
    const t=text[lang];
    assert.equal(findTopics('现金流拆解',lang)[0].key,'cashCases');
    assert.equal(findTopics('现金流分项',lang)[0].key,'cashMethods');
    assert.equal(topic('cashCases',lang).href,'cash.html#'+lang);
    assert.ok(topic('cashMethods',lang).href.endsWith('cash-accounts'+(lang==='zh'?'.zh-CN':'')+'.md'));
    assert.equal(copy[lang].accounts.title,t.title);
    assert.equal(copy[lang].accounts.labels.length,4);
    for(const [id,queries] of Object.entries({lenovo:['Lenovo cash','联想 现金流'],txn:['TXN cash','德仪 应收'],
                                             nintendo:['Nintendo cash','任天堂 存货'],tagen:['000090 cash','天健 库存']})){
      for(const q of queries) assert.ok(findTopics(q,lang).some(r=>r.href===cashLink(id,companyYear[id],lang)));
      assert.ok(t.leads[id]&&t.scopes[id]);
      assert.equal(t.notes[id].length,dates(id).length);
      for (const year of dates(id)){
        const r=annual(id,year);
        assert.ok(t.notes[id][year-2020]&&t.printed[r.unit]&&t.units[r.unit]&&t.basis[r.basis]);
      }
    }
  }
});
