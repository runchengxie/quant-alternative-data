import assert from 'node:assert/strict';
import {test} from 'node:test';
import {inventory,view,sync,detailLink,firms,bases,years,category,cohort,windowFor,plotFor,original} from '../docs/inventory-model.mjs';
import {copy} from '../docs/inventory-copy.mjs';
import {companies,manufacturers,inventoryLink} from '../docs/rd-companies.mjs';
import {findTopics,topic} from '../docs/library.mjs';
import {annualFilings} from '../docs/rd-annual.mjs';

test('Each side links to the reviewed edition and the original publication date',()=>{
  assert.deepEqual(firms,manufacturers);
  const links=new Set();
  for(const id of firms) {
    const {rows,unit,ticker}=inventory[id],ref=annualFilings[id];
    assert.equal(ticker,companies[id][0]);
    assert.equal(unit,ref.unit);
    for(const [i,r] of rows.entries()){
      const {end,published,sales,document,url}=ref.rows[i];
      assert.deepEqual([r.end,r.published,r.sales,r.document],[end,published,sales,document]);
      if(url)assert.equal(r.url,url);
      assert.ok(Math.abs(sales-r.cost-r.gross)<=(url?1:0));
      assert.equal(original(r,'incomePage'),r.url+'#page='+r.incomePage);
      assert.equal(original(r,'inventoryPage'),r.url+'#page='+r.inventoryPage);
      assert.ok(r.url.startsWith('https://')&&!r.url.includes('hkexnews'));
      links.add(r.url);
    }
  }
  assert.equal(links.size,40);
  assert.throws(()=>windowFor('nintendo',2025));
  assert.deepEqual(windowFor('electron',2022).row.components,{finished:183512,work:144330,materials:146002});
});

test('The same count need not mean the same cases',()=>{
  const full=cohort('all');
  assert.deepEqual(full.build,{count:15,sold:11,held:10,both:8,fell:8,joint:5});
  assert.deepEqual(full.others,{count:12,sold:5,held:9,both:4,fell:3,joint:2});
  assert.deepEqual(full.rows.filter(r=>!r.keep).map(({id,year})=>[id,year]),
    [['electron',2021],['electron',2022],['advantest',2019]]);
  const [end,avg]=['closing','average'].map(cohort);
  assert.deepEqual(end.rows.filter(r=>r.keep).map(r=>r.row),avg.rows.filter(r=>r.keep).map(r=>r.row));
  assert.deepEqual([end,avg].map(r=>[r.build.both,r.build.count,r.others.both,r.others.count]),
    [[8,13,2,8],[7,11,3,10]]);
  const row=windowFor('lenovo',2024).row;
  assert.deepEqual(bases.map(k=>category(row,k)),['both','both','amount']);
});

test('All issuer plots share the same axes and breaks never look like zero',()=>{
  for(const metric of ['sales','margin']){
    const shared=plotFor(firms[0],metric).ticks;
    const zero=shared.find(t=>t.value===0).bottom;
    for(const id of firms){
      const {series,ticks}=plotFor(id,metric);
      assert.deepEqual(ticks,shared);
      assert.deepEqual(series.map(d=>d.year),years);
      for(const r of series){
        const {row}=windowFor(id,r.year);
        if(row.phase==='policy'){assert.deepEqual(r,{year:r.year,value:null});continue}
        assert.equal(r.value,metric==='sales'?row.growth:row.margin_change);
        assert.ok(r.value!==0&&r.bottom>=0&&r.height>0&&r.bottom+r.height<=100);
        assert.ok(Math.abs((r.value<0?r.bottom+r.height:r.bottom)-zero)<1e-10);
      }
    }
  }
});

test('Reject unreviewed identifiers and keep language, company, filters and prior links separate',()=>{
  assert.deepEqual(view(new URLSearchParams('year=2026&company=__proto__&metric=constructor&basis=bogus')),
    {id:'advantest',year:2024,metric:'sales',basis:'all'});
  for(const lang of ['en','zh']){
    assert.ok(topic('inventoryMethods',lang).href.endsWith(lang==='zh'?'inventory.zh-CN.md':'inventory.md'));
    assert.equal(topic('inventory',lang).href,'inventory.html#'+lang);
    for(const id of firms){
      assert.ok(copy[lang].mix[id]);
      assert.ok(findTopics(companies[id][0]+' 库存',lang).some(t=>t.href===inventoryLink(id,lang)));
      assert.equal(inventoryLink(id,lang,2025),inventoryLink(id,lang));
      for(const year of years)for(const basis of bases)for(const metric of ['sales','margin']){
        const state={id,year,basis,metric};
        const url=new URL(detailLink(state,lang),'https://example.test/');
        assert.equal(url.hash,'#'+lang);
        assert.deepEqual(view(url.searchParams),state);
        assert.equal(sync(new URLSearchParams('sector=chips'),state).get('sector'),'chips');
        if(basis==='all'&&metric==='sales')assert.equal(detailLink(state,lang),inventoryLink(id,lang,year));
        assert.ok(copy[lang].groups[category(windowFor(id,year).row,basis)]);
      }
    }
  }
});
