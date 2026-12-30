import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {evidence} from '../docs/pair-data.mjs';
import {copy} from '../docs/pair-copy.mjs';
import {comparisons} from '../docs/rank-evidence.mjs';
import {markets,years,rules,position,reading,result,scenario,balance,view,sync,previousList,link,format,cashBands}
  from '../docs/pair-model.mjs';
import {findTopics,topic} from '../docs/library.mjs';

const pin=JSON.parse(readFileSync(new URL('../artifacts/studies/profit-pairs.json',import.meta.url)));
const sum=arr=>arr.reduce((a,b)=>a+b,0);
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,a+' vs '+b);

test('The reviewed market aggregates match the independent replay including omission ranges',()=>{
  assert.equal(createHash('sha256').update(JSON.stringify(evidence)+'\n').digest('hex'),
    '60b1130845ff4dd8bf3dd03aebf92c54244ede0bbf36ed1a8e76b3eaba1cb21f');
  assert.deepEqual(Object.keys(evidence),markets);
  assert.deepEqual(years,[2019,2020,2021,2022,2023,2024]);
  for(const m of markets){
    const data=evidence[m];
    assert.deepEqual(data.rows.map(r=>r.year),years);
    assert.deepEqual(data.rows.map(r=>r.eligible),pin.formed[m]);
    const prior=comparisons.filter(r=>r.market===m&&r.lag===0&&r.model==='cash');
    assert.deepEqual(prior.map(r=>r.formed),pin.formed[m]);
    for(const r of data.rows){
      const [tight,normal,loose]=r.paired;
      assert.ok(tight<=normal&&normal<=loose&&loose*2<=r.eligible);
      assert.ok(r.equal+sum(r.any)+sum(r.agree)<=normal);
      assert.ok(sum(r.narrow)<=tight&&sum(r.wide)<=loose);
      assert.deepEqual(Object.keys(r).sort(),['year','eligible','paired','equal',...rules].sort());
      for(const k of rules){
        assert.equal(r[k].length,6);
        assert.ok(r[k].every(x=>Number.isSafeInteger(x)&&x>=0));
      }
      r.main.forEach((n,i)=>{
        assert.equal(n,r.positive[i]+r.other[i]);
        assert.ok(n>=r.large[i]&&n<=r.any[i]);
      });
      const {rate,low,high}=reading(r.main);
      assert.ok(position(low)>=0&&position(high)<=100&&rate>=low&&rate<=high);
      const lows=data.rows.filter(v=>v!==r).map(v=>reading(v.main).low);
      const omit=sum(lows)/lows.length;
      assert.ok(omit>=data.year.min[1]-1e-9&&omit<=data.year.max[1]+1e-9);
    }
  }
});

test('Rates give equal weight to years, including hypothetical outcomes on each side',()=>{
  const {rate}=format('en'),cn=result('CN',null),us=result('US',null),kr=result('KR',null);
  assert.equal(cn.total+us.total+kr.total,4084);
  assert.deepEqual([cn,us,kr].map(r=>[r.total,r.missing,rate(r.rate),rate(r.low),rate(r.high),r.above]),
    [[1646,45,'56.7%','55.0%','58.0%',6],[1618,335,'59.3%','47.1%','67.6%',1],[820,100,'58.4%','51.2%','63.4%',5]]);
  assert.notEqual(rate(us.rate),rate(us.wins*100/us.known));
  close(scenario(us,balance(us)),50);
  assert.equal(rate(balance(us)),'14.1%');
  assert.equal(balance(cn),null);
  assert.equal(balance(kr),null);
  for(const m of markets){
    for(const k of rules){
      const r=result(m,null,k);
      const annual=years.map(y=>result(m,y,k));
      close(r.rate,sum(annual.map(v=>100*(v.wins+v.ties/2)/v.known))/6);
      for(const s of [0,28,100]){
        close(scenario(r,s),sum(annual.map(v=>(100*(v.wins+v.ties/2)+s*v.missing)/v.total))/6);
      }
    }
  }
  for(const rule of ['narrow','wide']){
    assert.ok(result('CN',null,rule).low>50);
    assert.ok(result('KR',null,rule).low<50);
  }
});

test('The additional cash bands partition the same matches before computing each rate',()=>{
  for(const m of markets){
    const split=cashBands(m);
    for(const name of ['wins','losses','ties','cashAbsent','peerAbsent','both']){
      assert.equal(sum(split.map(r=>r[name])),result(m,null,'any')[name]);
    }
    assert.deepEqual({...split[2]},result(m,null,'large'));
  }
  const {rate}=format('en');
  const [small,mid,large]=cashBands('CN');
  assert.deepEqual([small,mid,large].map(x=>[x.total,rate(x.rate)]),[[2393,'48.2%'],[1101,'56.7%'],[545,'56.8%']]);
  assert.ok(small.high<50&&mid.low>50&&large.low>50);
  assert.ok(cashBands('US').every(v=>v.low<50&&v.high>50));
  assert.equal(rate(cashBands('KR')[2].low),'50.1%');
});

test('Ties, absent labels and empty denominators are distinct',()=>{
  const r=reading([1,2,1,1,1,1]);
  assert.equal(r.rate,37.5);
  close(r.low,150/7);
  close(r.high,450/7);
  assert.equal(reading([0,0,0,1,1,1]).rate,null);
  assert.equal(reading([0,0,0,0,0,0]).high,null);
  assert.equal(scenario(result('CN',2023),0),scenario(result('CN',2023),100));
});

test('Pair controls cannot steal a previous cover, and share links keep the exact scenario',()=>{
  for(const q of ['story=selection','listRule=both','listYear=2024'])assert.ok(previousList(new URLSearchParams(q)));
  const p=new URLSearchParams('pairYear=2022&sector=chips');
  assert.ok(!previousList(p));
  const state=view(p,true);
  assert.equal(state.year,2022);
  sync(p,state,true);
  assert.equal(p.get('sector'),'chips');
  assert.ok(!p.has('year')&&!p.has('market'));
  assert.deepEqual(view(new URLSearchParams('market=GB&assume=101&year=2018')),{market:'CN',share:0,year:null});
  for(const lang of ['en','zh']){
    const t=copy[lang];
    assert.equal(t.names.length,rules.length);
    assert.ok(topic('profitPairMethods',lang).href.endsWith(lang==='en'?'profit-pairs.md':'profit-pairs.zh-CN.md'));
    assert.equal(findTopics('反超',lang)[0].href,'profit-pairs.html#'+lang);
    for(const m of markets)for(const year of [...years,null]){
      const next=new URL(link(m,year,lang),'https://example.org/');
      assert.equal(next.hash,'#'+lang);
      assert.deepEqual(view(next.searchParams),{market:m,year,share:0});
      const saved={market:m,year,share:100};
      assert.deepEqual(view(sync(next.searchParams,saved)),saved);
    }
  }
});
