import {test} from 'node:test';
import assert from 'node:assert/strict';
import {versions,rows,choose,inspect,primary,jump,dates,bridge} from '../docs/business-mix-model.mjs';
import {copy} from '../docs/business-mix-copy.mjs';
import {topic,findTopics} from '../docs/library.mjs';

test('The note and the group statement agree to the fen in all three periods',()=>{
  assert.deepEqual(rows.map(r=>r[0]),[2023,2024,2025]);
  for(const [year,revenue,cost,main,direct,other,indirect] of rows) {
    assert.equal(main+other,revenue);
    assert.equal(direct+indirect,cost);
    const data=inspect(2,year);
    assert.equal(data.other.profit+data.main.profit,data.total.profit);
    assert.equal(data.total.profit,revenue-cost);
    assert.equal(data.gap,data.total.margin-data.main.margin);
    assert.ok(data.salesShare>0&&data.profitShare>0&&data.profitShare<25);
  }
  const a=inspect(0,2024);
  assert.equal(a.total.profit,2030608431);
  assert.equal(a.other.profit,456277674);
  assert.equal(a.salesShare.toFixed(2),'2.99');
  assert.equal(a.profitShare.toFixed(2),'22.47');
  assert.equal(a.other.margin.toFixed(2),'80.40');
  assert.equal(inspect(2,2025).profitShare.toFixed(2),'2.29');
  assert.equal(inspect(2,2025).salesShare.toFixed(2),'3.37');
  assert.ok(inspect(2,2025).gap<0);
});

test('Separate sales mix from the shrinking gross profit denominator',()=>{
  assert.equal(bridge(0,2023),null);
  const last=bridge(2,2025);
  assert.deepEqual(last,{main:4090733798,other:-323587363,total:3767146435});
  assert.throws(()=>bridge(1,2025),RangeError);
  for(const v of [0,1,2]) {
    assert.deepEqual(bridge(v,2024),{main:-1699982111,other:244019721,total:-1455962390});
    const d=inspect(v,2024);
    assert.equal(d.total.ratio.toFixed(2),'2.69');
    assert.equal(d.main.ratio.toFixed(2),'2.08');
    assert.equal(d.other.ratio.toFixed(2),'0.60');
    assert.equal(d.assets,75617391729);
    assert.ok(Math.abs(d.main.ratio+d.other.ratio-d.total.ratio)<1e-12);
  }
});

test('Original product split, later correction and the note stay distinct',()=>{
  assert.deepEqual(dates,['2025-04-29','2025-06-23','2026-04-29']);
  for(const v of [0,1,2]) {
    const d=inspect(v,2024);
    assert.equal(d.total.revenue,19007331100);
    assert.equal(d.other.revenue,567530945);
    assert.equal(d.product,v===0?19007331100:18439800155);
    assert.equal(d.residual,v===0?null:567530945);
    assert.equal(d.productShare.toFixed(2),v?'97.01':'100.00');
    assert.equal(versions[v].note,[154,155,153][v]);
    assert.equal(versions[v].statement,[81,81,82][v]);
    assert.ok(primary(v,2024).note.endsWith('#page='+versions[v].note));
    assert.ok(primary(v,2024).product.endsWith('#page=15'));
    assert.equal(Boolean(primary(v,2024).notice),v>0);
    assert.ok(primary(v,2024).note.includes('/'+dates[v]+'/'));
  }
  assert.ok(primary(2,2023).note.includes('/2025-06-23/'));
  assert.equal(inspect(1,2023).productShare.toFixed(2),'96.92');
  assert.equal(inspect(2,2025).productShare.toFixed(2),'96.63');
  assert.throws(()=>inspect(1,2025),RangeError);
  assert.throws(()=>primary(0,2025),RangeError);
});

test('Date selection and screen links never advance across an unpublished filing',()=>{
  const state=query=>choose(new URLSearchParams(query));
  assert.deepEqual(state(''),{v:2,year:2024});
  for(const [day,v] of [['2025-04-28',-1],['2025-04-29',0],['2025-06-22',0],
    ['2025-06-23',1],['2026-04-28',1],['2026-04-29',2],['2026-02-30',-1],['bad',-1]]) {
    assert.deepEqual(state('at='+day+'&year=2025'),{v,year:v===2?2025:2024});
  }
  for(const lang of ['zh','en']) {
    assert.equal(findTopics('300152',lang)[0].href,topic('business',lang).href);
    assert.equal(copy[lang].vintages.length,versions.length);
    for(const [v,at] of dates.entries()) {
      const link=jump(v,2024,lang);
      assert.equal(link,'business-mix.html?at='+at+'&year=2024#'+lang);
      assert.deepEqual(state(link.split('?')[1].split('#')[0]),{v,year:2024});
    }
  }
});
