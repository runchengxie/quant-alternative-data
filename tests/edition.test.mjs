import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {library,topic,findTopics} from '../docs/library.mjs';
import {copy,cohort,series,featureYear,groups,stories,studyLink} from '../docs/edition.mjs';
import {years} from '../docs/vintage-data.mjs';

const read=name=>readFileSync(new URL('../docs/'+name,import.meta.url),'utf8');
const data=read('decade-data.js');
const [cash]=JSON.parse(data.slice(data.indexOf('['),data.lastIndexOf(']')+1));

test('Compare identical companies and distinguish missing inputs from zero pairs',()=>{
  assert.equal(cohort,185);
  assert.equal(featureYear,2020);
  assert.deepEqual(series.find(s=>s.year===featureYear).values,[160,114,0]);
  assert.deepEqual(series.at(-1).values,[null,107,null]);
  assert.deepEqual(series.map(s=>s.year),years.map(row=>row[0]));
  for(const [i,row] of series.entries()) {
    assert.deepEqual(row.values,[years[i][1],years[i][4],years[i][3]]);
    assert.ok(row.values.every(v=>v===null || Number.isInteger(v)&&v>=0&&v<=cohort));
  }
});

test('All topics appear once in the library and use the native theme without a second color conversion',()=>{
  assert.deepEqual(groups.flat().sort(),Object.keys(library).filter(key=>key!=='overview').sort());
  for(const key of Object.keys(library)) {
    const page=topic(key,'en');
    if(page.external) continue;
    const html=read(page.href.split(/[?#]/)[0]);
    assert.ok(html.includes('<meta name="darkreader-lock">'),key);
    assert.match(html,/src="theme.js"/);
    assert.match(html,/id="appearance"/);
  }
});

for(const lang of ['zh','en']) {
  test('Headlines, annual observations and project links match their detail views · '+lang,()=>{
    const notes=stories(lang,cash.summary);
    assert.ok(notes.every(n=>n.url.endsWith('#'+lang)&&n.title&&n.section));
    assert.equal(notes.find(n=>n.key==='pilot').url,'projects.html?project=actuator#'+lang);
    assert.match(notes.find(n=>n.key==='cash').text,/0\.105/);
    for(const count of [51,26,37]) assert.ok(notes.find(n=>n.key==='exits').text.includes(count));
    assert.ok(copy[lang].intro(cohort,114).includes(114));
    for(const {year} of series) assert.equal(studyLink(year,lang),'vintages.html?year='+year+'#'+lang);
    for(const query of ['直线执行器','linear actuator']) {
      assert.equal(findTopics(query,lang)[0]?.href,'projects.html?project=actuator#'+lang);
    }
  });
}
