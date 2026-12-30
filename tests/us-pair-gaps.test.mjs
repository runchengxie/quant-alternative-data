import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {records} from '../docs/us-pair-data.mjs';
import {evidence} from '../docs/pair-data.mjs';
import {verifyThrough} from '../docs/us-verification.mjs';
import {years,reading,result,format} from '../docs/pair-model.mjs';
import {topic,findTopics} from '../docs/library.mjs';

const pins=JSON.parse(readFileSync(new URL('../artifacts/studies/us-pair-gaps.json',import.meta.url)));
const sha=x=>createHash('sha256').update(JSON.stringify(x)+'\n').digest('hex');
const sum=values=>values.reduce((n,x)=>n+x,0);

test('Only approved annual counts from both archive replays reach the page',()=>{
  assert.equal(sha(records),'f9b5503a8f43ddf43e727b8eadd492f7fb658048985197e172025a13c2b77f77');
  assert.equal(sha(evidence),pins.pairs);
  assert.deepEqual(records.map(r=>r.year),years);
  assert.deepEqual(records.map(r=>r.may),pins.may);
  assert.deepEqual(records.map(r=>r.may),evidence.US.rows.map(r=>r.main));
  for(const r of records){
    const {year,...groups}=r;
    assert.deepEqual(Object.keys(groups),['may','august','reasons','late','known','unresolved','absent']);
    assert.deepEqual(Object.values(groups).map(a=>a.length),[6,6,10,10,7,7,7]);
    assert.ok(Object.values(groups).flat().every(x=>Number.isSafeInteger(x)&&x>=0));
    const m=reading(r.may),a=reading(r.august);
    assert.equal(m.total,a.total);
    assert.equal(sum(r.reasons),2*m.total);
    assert.equal(r.reasons[0],r.known[0]);
    assert.equal(r.known[0],2*m.known+m.cashAbsent+m.peerAbsent);
    assert.equal(r.unresolved[0],m.missing+m.both);
    assert.equal(r.absent[0],r.reasons[1]);
    assert.equal(sum(r.late),r.reasons[2]);
    assert.equal(r.unresolved[0]-r.late[0],a.missing+a.both);
    assert.ok(a.known-m.known<=r.late[0]);
    for(const k of ['wins','losses','ties'])assert.ok(a[k]>=m[k]);
    for(const k of ['known','unresolved','absent']){
      const [n,reg,list,both,...other]=r[k];
      assert.ok(both<=reg&&both<=list&&reg+list-both<=n);
      assert.ok(other.every(v=>v<=n));
    }
    assert.ok(r.absent.every((v,i)=>v<=r.unresolved[i]));
    assert.equal(verifyThrough(year).may.rate,result('US',year).rate);
  }
});

test('The cutoff changes labels only and a notice under both forms counts once',()=>{
  const {may,august,missing,known,noReport,groups,added}=verifyThrough(null);
  assert.equal(may.total,1618);
  assert.equal(may.missing,335);
  assert.equal(may.rate,result('US',null).rate);
  assert.equal(august.known-may.known,16);
  assert.equal(added,18);
  assert.deepEqual(groups,[281,34,0,5,0,12,26,0,0]);
  assert.deepEqual([noReport.total,noReport.notices,noReport.other,noReport.foreign],[281,245,0,4]);
  assert.deepEqual([missing.total,missing.notices,known.total,known.notices],[358,257,2878,187]);
  const {rate}=format('en');
  assert.deepEqual([missing.share,known.share,may.rate,august.rate,august.low,august.high].map(rate),
    ['71.8%','6.5%','59.3%','59.5%','47.9%','67.4%']);
  assert.notEqual(august.rate,100*august.wins/august.known);
  assert.deepEqual([verifyThrough(2022).may.known,verifyThrough(2022).august.known],[234,240]);
  assert.deepEqual(verifyThrough(2024).may,verifyThrough(2024).august);
  for(const lang of ['zh','en']){
    const href=topic('usPairMethods',lang).href;
    assert.ok(href.includes('us-pair-gaps'));
    for(const q of ['美股 登记 通知','SEC matched pairs'])assert.equal(findTopics(q,lang)[0].href,href);
  }
});
