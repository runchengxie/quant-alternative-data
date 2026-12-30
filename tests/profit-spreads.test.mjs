import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {observations} from '../docs/spread-data.mjs';
import {evidence} from '../docs/pair-data.mjs';
import {topic,findTopics} from '../docs/library.mjs';
import {cashFloors,levels,markets,years,losses,contest,series,switches,results,size,
  omissions,labels,view,isPairs,sync,link} from '../docs/spread-model.mjs';

const sum=a=>a.reduce((x,y)=>x+y,0);
const two=v=>v.toFixed(2);
const digest=v=>createHash('sha256').update(JSON.stringify(v)+'\n').digest('hex');
const pin=JSON.parse(readFileSync(new URL('../artifacts/studies/profit-spreads.json',import.meta.url)));

test('The annual comparisons keep both original sets of industry peers',()=>{
  assert.equal(pin.pairs,digest(evidence));
  assert.equal(pin.design,'321a65e51ec6a7b202641f04240a043db36a727961ef2c82778017cea5e72657');
  assert.equal(digest(observations),'f9d853e8e9ff9915bb6bfb2dcb6d5410029b227e86b06e8bad3c5d28c583fa40');
  assert.deepEqual(Object.keys(observations),markets);
  for(const market of markets){
    const {rows,omit}=observations[market];
    assert.deepEqual(rows.map(v=>v.year),years);
    assert.deepEqual(Object.keys(omit),['issuers','repeated','min','max']);
    for(const [i,r] of rows.entries()){
      const prior=evidence[market].rows[i];
      assert.deepEqual(Object.keys(r),['year','main','positive','leads','totals','median2','losses',
        'profitable','smaller','larger']);
      for(const key of ['main','positive','year'])assert.deepEqual(r[key],prior[key]);
      for(const [rule,counts,limit] of [['main',r.losses,80],['positive',r.profitable,40]]){
        assert.equal(counts.length,9);
        assert.ok(counts.every((n,i)=>Number.isSafeInteger(n)&&n>=0&&n<=r.losses[i]));
        const x=losses(counts);
        assert.equal(x.total,sum(r[rule]));
        assert.equal(x.known,sum(r[rule].slice(0,3)));
        assert.deepEqual([x.highUnknown-x.absent,x.peerUnknown-x.absent,x.absent],r[rule].slice(3));
        assert.equal(x.high+x.peer,2*x.both+x.highOnly+x.peerOnly);
        assert.ok(x.cashRate>=0&&x.cashRate<=limit&&x.peerRate>=0&&x.peerRate<=limit);
      }
      let last=r.main;
      for(const [j,[a,b]] of r.leads.entries()){
        assert.ok(0<=a&&a<=last[0]&&0<=b&&b<=last[1]);
        assert.ok(Math.abs(r.totals[j+1])<=levels[j]*10000*sum(r.main.slice(0,3)));
        last=[a,b];
      }
      const floors=cashFloors.map(f=>results([r],f));
      assert.ok(floors[0].total<=sum(prior.any)&&floors[2].total>=sum(prior.large));
      for(const k of ['ahead','behind','close','missing']){
        assert.ok(floors[0][k]>=floors[1][k]&&floors[1][k]>=floors[2][k]);
      }
    }
  }
});

test('Enumerate all loss assignments for each combination of up to two incomplete pairs',()=>{
  const possible=(index)=>{
    const status=n=>n===2?[1,0]:[1-n];
    return status(index%3).flatMap(y=>status(Math.floor(index/3)).map(x=>y-x));
  };
  for(let a=0;a<9;a++)for(let b=0;b<9;b++){
    const counts=Array(9).fill(0);
    counts[a]++;counts[b]++;
    const r=losses(counts);
    const all=possible(a).flatMap(x=>possible(b).map(y=>50*(x+y)));
    assert.equal(r.low,Math.min(...all));
    assert.equal(r.highEnd,Math.max(...all));
    if(!r.known)assert.equal(r.gap,null);
  }
  assert.equal(contest([0,0,0,2]).gap,null);
  assert.equal(losses(Array(9).fill(0)).low,null);
});

test('The profitable subset keeps known sides and gives each pairing year equal weight',()=>{
  const sample=markets.map(m=>switches(series(m)));
  assert.deepEqual(sample.map(x=>[x.total,x.known,...[x.cashRate,x.peerRate,x.gap,x.low,x.highEnd].map(two)]),
    [[1446,1407,'11.84','16.19','4.35','3.29','6.12'],[555,454,'19.88','32.41','12.53','2.34','20.62'],
      [555,502,'16.53','24.58','8.05','3.82','13.95']]);
  assert.equal(sum(sample.map(x=>x.total)),2556);
  assert.equal(sum(sample.map(x=>x.known)),2363);
  const us=switches(series('US',2024));
  assert.deepEqual([us.total,us.known,us.high,us.peer,us.highConfirmed,us.highUnknown,
    us.peerConfirmed,us.peerUnknown,us.absent],[85,65,14,20,17,8,21,13,1]);
  assert.equal(us.low,-400/85);
  assert.equal(us.highEnd,20);
  assert.equal(switches(series('US',2019)).gap,0);
  assert.ok(switches(series('US'),true).low<0);
  assert.notEqual(sample[1].gap,100*(sample[1].peer-sample[1].high)/sample[1].known);
  const cn=switches(series('CN',2024));
  assert.ok(cn.gap>cn.highEnd&&cn.highEnd===100*16/232);
  assert.equal(switches(series('KR',2021)).low,0);
});

test('A lead has to clear the margin. A bounded difference is not an uncapped mean',()=>{
  assert.deepEqual(markets.map(m=>results(series(m))).map(x=>[x.ahead,x.behind,x.close,x.missing,two(x.gap)]),
    [[718,509,374,45,'12.96'],[721,489,73,335,'18.06'],[386,257,77,100,'18.08']]);
  for(const m of markets){
    const rows=series(m);
    const main=results(rows);
    assert.equal(switches(rows,true).total,main.total);
    assert.equal(size(rows).low,null);
    assert.equal(size(rows).highEnd,null);
    const {issuer,year}=omissions(m);
    assert.ok(issuer.repeated>0&&issuer.repeated<issuer.issuers);
    [main.gap,size(rows).mean,size(rows,5).mean].forEach((v,i)=>{
      for(const scope of [year,issuer])assert.ok(scope.min[i]<=v&&scope.max[i]>=v);
    });
    for(const cap of levels){
      const s=size(rows,cap);
      assert.ok(s.low>=-cap&&s.low<=s.mean&&s.mean<=s.highEnd&&s.highEnd<=cap);
    }
  }
  const cn=series('CN',2024),r=results(cn);
  assert.deepEqual([r.ahead,r.behind,two(size(cn).mean),two(size(cn,5).mean)],[136,95,'-1.51','0.53']);
  assert.throws(()=>results(cn,5,2),RangeError);
  assert.throws(()=>results(cn,3,5),RangeError);
  assert.throws(()=>size(cn,7),RangeError);
});

test('Links retain the year and sample without stealing older cover parameters',()=>{
  assert.ok(isPairs(new URLSearchParams('pairYear=2024')));
  assert.ok(isPairs(new URLSearchParams('story=pairs')));
  assert.ok(!isPairs(new URLSearchParams('lossYear=2024')));
  assert.deepEqual(view(new URLSearchParams('year=2018&market=JP&base=abc')),{year:null,market:'CN',all:false});
  const p=new URLSearchParams('keep=ok&year=2022&base=all');
  assert.equal(view(p,true).year,null);
  assert.equal(view(p,true).all,false);
  sync(p,{market:'US',year:null,all:false});
  assert.equal(p.toString(),'keep=ok&market=US');
  for(const lang of ['en','zh']){
    assert.equal(findTopics('转亏',lang)[0].key,'profitSpreads');
    assert.equal(topic('profitSpreads',lang).href,'profit-spreads.html#'+lang);
    assert.ok(topic('spreadMethods',lang).href.endsWith(lang==='en'?'profit-spreads.md':'profit-spreads.zh-CN.md'));
    assert.equal(labels(lang).signed(-1.235),'−1.24');
    assert.equal(labels(lang).interval({low:null,highEnd:null}),'—');
    assert.equal(labels(lang).interval({low:1.01,highEnd:1.01}),'+1.01');
    assert.equal(labels(lang).interval({low:.166,highEnd:.173}),'≈+0.17');
    for(const market of markets)for(const year of [null,...years])for(const all of [true,false]){
      const state={market,year,all},url=new URL(link(state,lang),'https://example.org/');
      assert.deepEqual(view(url.searchParams),state);
      assert.equal(url.hash,'#'+lang);
    }
  }
});
