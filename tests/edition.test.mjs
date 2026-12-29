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
    assert.match(notes.find(n=>n.key==='korea').text,/0\.473.*0\.218/);
    assert.equal(notes.find(n=>n.key==='korea').url,'kr-cash.html#'+lang);
    assert.equal(stories(lang,cash.summary,'inventory').find(n=>n.key==='margin').url,'reading.html?compare=000789#'+lang);
    assert.equal(stories(lang,cash.summary,'growth').find(n=>n.key==='spending').url,'spending.html?company=lenovo&year=2024#'+lang);
    assert.equal(notes.some(n=>n.key==='exits'||n.key==='vintage'),false);
    assert.ok(groups[1].includes('exits')&&groups[1].includes('vintage'));
    const comparison=copy[lang].intro(5,4);
    assert.match(comparison,lang==='zh'?/沪深 A 股年年如此.*美股样本中有 4 年/:/all five years.*4 of five/);
    assert.match(copy[lang].intro(3,2),lang==='zh'?/有 3 年如此.*有 2 年/:/3 years.*2 of five/);
    for(const {year} of series) assert.equal(studyLink(year,lang),'vintages.html?year='+year+'#'+lang);
    for(const query of ['直线执行器','linear actuator']) {
      assert.equal(findTopics(query,lang)[0]?.href,'projects.html?project=actuator#'+lang);
    }
  });
}

import {issue,leaf} from '../docs/issue-model.mjs';

test('The special issue keeps the same annual cohort, source and localized links',()=>{
  for(const lang of ['en','zh']){
    assert.equal(issue(lang,1999).year,featureYear);
    assert.equal(findTopics('研究专题',lang)[0].href,'issue.html#'+lang);
    assert.equal(findTopics('投资研究',lang)[0].href,'growth.html#'+lang);
    for(const {year,values} of series){
      const view=issue(lang,year);
      assert.equal(view.year,year);
      assert.equal(view.original,values[1]);
      assert.ok(view.caption.includes(String(values[1])));
      assert.equal(view.articles[0][2],studyLink(year,lang));
      assert.equal(view.articles.length,4);
      for(const [title,summary,url] of view.articles){
        assert.ok(title && summary && url.endsWith('#'+lang));
        assert.ok(read(url.split(/[?#]/)[0]).includes('navigation.mjs'));
      }
      if(values[0]===null)assert.match(view.articles[0][1],/2025/);
      else assert.equal(values[2],0);
    }
  }
  const paths=Array.from({length:cohort},(_,i)=>leaf(i));
  assert.equal(new Set(paths).size,185);
  assert.ok(paths.every(path=>!path.includes('NaN')));
});

import {issueYear} from '../docs/annotations.mjs';

test('Repeated changes keep updating the issue even when its link is absolute',()=>{
  const link={href:'https://example.org/research/issue.html#zh'};
  globalThis.document={getElementById:id=>id==='atlas-issue'?link:null};
  try {
    for(const year of [2020,2018,2024]){
      issueYear(year);
      assert.equal(link.href,'https://example.org/research/issue.html?year='+year+'#zh');
    }
  } finally {
    delete globalThis.document;
  }
});

test('Release audit links open both instructions from the directory and search',()=>{
  for(const [lang, file] of [['en','event-study.md'],['zh','event-study.zh-CN.md']]){
    const {href}=topic('releases',lang);
    assert.ok(href.endsWith('/docs/'+file));
    assert.ok(findTopics('NASDAQ',lang).some(item=>item.href===href));
    assert.match(read(file), /release-coverage/);
  }
});
