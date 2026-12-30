import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {joint} from '../docs/sec-joint-data.mjs';
import {cashReplay} from '../docs/cash-replay.mjs';
import {scopeChange,preview,screen,stats,studyLink,summary,tableFor,view} from '../docs/cash-study.mjs';
import {copy} from '../docs/cash-forecast-copy.mjs';
import {findTopics} from '../docs/library.mjs';

const load=path=>readFileSync(new URL('../'+path,import.meta.url));
const pins=JSON.parse(load('artifacts/studies/sec-joint.json'));
const profiles={all:cashReplay.US,legacy:cashReplay.US_distinct,ever:joint.ever,dated:joint.dated};

test('Both languages lead from the shared filing search to the study and its data checks',()=>{
  for(const lang of ['zh','en'])for(const term of ['联合申报','shared accession']){
    const results=findTopics(term,lang);
    assert.ok(results.find(r=>r.key==='cashForecast').href.endsWith('cash-forecast.html#'+lang));
    const name=lang==='zh'?'sec-joint.zh-CN.md':'sec-joint.md';
    assert.ok(results.find(r=>r.key==='jointMethods').href.endsWith('/'+name));
    assert.match(load('docs/'+name).toString(),/joint=dated/);
  }
});

test('The two forecast snapshots and the two kinds of shared numbers stay distinct',()=>{
  for(const [file,digest] of [['cash-replay.mjs',pins['cash-replay.mjs']],['sec-joint-data.mjs',pins.chart]])
    assert.equal(createHash('sha256').update(load('docs/'+file)).digest('hex'),digest);
  const s=joint.scope;
  assert.equal(s.companies+s.pages+s.other,1004257);
  assert.deepEqual([s.orphan,s.orphan_repeats,s.orphan_unique,s.missing],[101,1,0,0]);
  assert.deepEqual([s.positive,s.positive_ciks,s.positive_linked,s.positive_in_scope],[9,2,1044,0]);
  assert.deepEqual([s.internal_ciks,s.legacy,s.wide,s.conflicts],[130,144,148,0]);
});

test('Every loss has one cause. Sharing in both years counts once',()=>{
  for(const [i,row] of joint.changes.entries()){
    for(const key of ['legacy','ever','dated','earlier']){
      const r=row[key],before=profiles[key==='earlier'?'dated':'all'][i],after=profiles[key==='earlier'?'ever':key][i];
      assert.equal(row.year,before.year);
      assert.equal(before.paired-after.paired,r.removed+r.formation_peers+r.outcome+r.outcome_peers);
      assert.equal(r.both+r.current+r.next+r.neither,r.removed+r.outcome);
      assert.ok(r.neither>=r.later);
    }
  }
  const old=scopeChange('legacy',null);
  assert.deepEqual([old.removed,old.formation_peers,old.both,old.current,old.next,old.neither],[30,6,24,1,1,4]);
  const y=scopeChange('dated',2020);
  assert.equal(y.outcome,1);
  assert.equal(scopeChange('earlier',null).later,2);
  assert.equal(scopeChange('legacy',2016).removed,6);
  assert.equal(scopeChange('dated',2016).removed,2);
});

test('Training includes the newly usable early records only after the gap',()=>{
  assert.deepEqual(preview.map(r=>[r.year,r.train,r.formed,r.paired]),[
    [2019,8,3,2],[2020,9,2,0],[2021,11,0,0],[2022,11,0,0],[2023,11,0,0],[2024,11,0,0]
  ]);
  for(const s of Object.values(profiles))for(const r of s){
    assert.equal(r.train_n,s.filter(row=>row.year<=r.year-2).reduce((sum,row)=>sum+row.paired,0));
  }
  assert.equal(summary(joint.dated).paired,2579);
  assert.equal(summary(joint.ever).paired,2577);
  for(const rows of Object.values(profiles)){
    const s=stats(rows,'extra');
    assert.equal(s.wins,2);
    assert.ok(s.low<0&&s.high>0);
  }
  assert.ok(Math.abs(stats(joint.dated,'extra').gain-.002625763717)<1e-9);
});

test('The legacy URL works alongside the dated rule, including invalid combinations',()=>{
  for(const [policy,rows] of Object.entries(profiles)){
    for(const year of [null,2016,2020,2024])for(const lang of ['zh','en']){
      const state=view(new URLSearchParams('market=US&sample=additional&test=extra'));
      state.year=year;
      screen(state,policy);
      const url=new URL(studyLink(state,lang),'https://atlas.example/');
      assert.deepEqual(view(url.searchParams),state);
      assert.equal(tableFor(state),rows);
    }
    assert.ok(copy.zh.rules[policy]&&copy.en.rules[policy]);
  }
  for(const q of ['market=US','market=CN&sample=additional']){
    const before=view(new URLSearchParams(q));
    assert.deepEqual(view(new URLSearchParams(q+'&joint=dated')),before);
  }
  assert.equal(tableFor(view(new URLSearchParams('market=US&sample=additional&joint=dated&exclude=0'))),cashReplay.US);
  assert.equal(tableFor(view(new URLSearchParams('market=US&sample=additional&joint=bogus'))),cashReplay.US_distinct);
});
