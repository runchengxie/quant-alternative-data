import {test} from 'node:test';
import assert from 'node:assert/strict';
import {copy} from '../docs/inventory-mix-copy.mjs';
import {selection,sync,compare,read,include,cases,screens,closes,business,scale} from '../docs/inventory-mix-model.mjs';
import {manufacturers} from '../docs/rd-companies.mjs';
import {findTopics,topic} from '../docs/library.mjs';

test('Each signed bar uses the same scale across the company and the change adds to the original',()=>{
  let n=0;
  for(const id of manufacturers)for(const year of closes){
    const {entries,mix,filing}=compare(id,year);
    assert.equal(mix.total,filing.stock);
    assert.equal(mix.end,filing.end);
    if(!entries.length){
      assert.ok(year===2018||id==='advantest'&&year===2019||id==='electron'&&year===2022);
      continue;
    }
    n++;
    assert.equal(entries.reduce((sum,r)=>sum+r.amount,0),mix.delta_total);
    for(const {key,amount,width} of entries){
      assert.ok(Math.abs(width*scale(id)/50-Math.abs(amount))<1e-6);
      assert.ok(width>=0&&width<=50);
      for(const lang of ['en','zh'])assert.ok(copy[lang].pieces[key]);
    }
  }
  assert.equal(n,33);
  assert.equal(scale('advantest'),64214);
  assert.equal(compare('xiaomi',2024).entries.at(-1).amount,-299733);
  assert.deepEqual(compare('lenovo',2024).entries.map(r=>r.key),['combined','finished','parts']);
  assert.equal(read('nintendo',2025).mix.rounding,1);
  assert.throws(()=>read('__proto__',2020));
});

test('Keep the counterexamples when the screen broadens',()=>{
  assert.deepEqual(screens.map(key=>cases(key).map(r=>[r.hits,r.total])),[
    [[4,4],[4,11],[0,0]],[[4,4],[4,9],[0,0]],[[3,3],[4,8],[0,0]],[[4,6],[6,13],[0,0]]
  ]);
  const ids=(k,ok)=>cases(k)[0].items.filter(c=>(c.mix.outcome==='both')===ok).map(c=>c.id+c.year);
  assert.deepEqual(ids('closing',true),['nintendo2023','electron2020','lenovo2021','xiaomi2024']);
  assert.deepEqual(ids('amount',false),['electron2019','xiaomi2021']);
  for (const key of screens){
    assert.ok(!include(read('nintendo',2025).mix,key));
    assert.ok(!include(read('electron',2021).mix,key));
    assert.ok(!include(read('advantest',2019).mix,key));
  }
});

test('Use only disclosed orders and separate a sales movement from the sales mix',()=>{
  assert.equal(read('advantest',2022).mix.orders,700316);
  assert.equal(read('advantest',2023).mix.orders,undefined);
  assert.deepEqual(business(2023),{sales:-73684,systems:-72710,percent:'98.7',other:-974});
  assert.deepEqual(business(2024),{sales:293200,systems:266586,percent:'90.9',other:26614});
  assert.throws(()=>business(2018));
  assert.equal(read('xiaomi',2021).mix.dated,'2022-03-22');
  assert.equal(read('xiaomi',2022).mix.dated,'2023-03-24');
  assert.equal(read('xiaomi',2023).source,read('xiaomi',2023).filing.url);
});

test('The timeline preserves every selected company, first and last year, screen and language',()=>{
  for(const lang of ['zh','en']){
    assert.equal(topic('mix',lang).href,'inventory-mix.html#'+lang);
    assert.ok(topic('mixMethods',lang).href.endsWith('inventory-mix'+(lang==='zh'?'.zh-CN':'')+'.md'));
    assert.ok(findTopics('库存构成',lang).some(p=>p.key==='mix'));
    for(const screen of screens)for(const year of closes)for(const id of manufacturers){
      const params=sync(new URLSearchParams('ref=prior'),{id,year,screen});
      assert.deepEqual(selection(params),{id,year,screen});
      assert.equal(params.get('ref'),'prior');
      assert.ok(copy[lang].scope[id]);
    }
  }
  assert.deepEqual(selection(new URLSearchParams('screen=constructor&company=__proto__&year=2028')),
    {id:'advantest',year:2024,screen:'closing'});
});
