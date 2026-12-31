import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

class Element {
  children = [];
  style = {};
  dataset = {};
  value = '';
  selectedIndex = 0;
  scrollIntoView() {this.scrolled=true;}
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
  setAttribute(name, value) { this[name] = value; }
}
function page(name,lang,search="") {
  const html = readFileSync('docs/'+name+'.html','utf8');
  const nodes = {};
  for (const [,id] of html.matchAll(/ id="([^"]+)"/g)) {
    assert.ok(!nodes[id],id);
    nodes[id] = new Element();
  }
  if (nodes.records) nodes.records.textContent = html.split('id="records">')[1].split('</script>')[0];
  const document = {
    getElementById:id=>nodes[id] || nodes.routes?.children.find(n=>n.id===id),
    documentElement:{}, createElement:()=>new Element()
  };
  const script = name==='projects' ? html.split('<script>')[1].split('</script>')[0] :
    readFileSync('docs/'+name+'.js','utf8');
  const data = ['decade','coverage'].includes(name) ? readFileSync('docs/'+name+'-data.js','utf8') : '';
  const history={replaceState(_state,_title,url){nodes.url=url;}};
  const years=name==='coverage'?readFileSync('docs/coverage-history.js','utf8'):'';
  runInNewContext(data+years+script,{document,URLSearchParams,location:{search,hash:'#'+lang},window:{
    addEventListener(name,handler) { if(name==='pageshow') nodes.show=handler; },
    requestAnimationFrame(fn){fn();}
  },history,Option:Element,renderAppearance(){}});
  for (const node of Object.values(nodes)) if (node.href) {
    if (node === nodes.correction) {
      assert.equal(node.href,"https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=178");
      continue;
    }
    if (node === nodes.cashNotice) {
      assert.equal(node.href,'https://static.cninfo.com.cn/finalpage/2026-06-13/1225367349.PDF#page=1');
      continue;
    }
    const path = node.href.split(/[?#]/)[0].replace('https://github.com/runchengxie/quant-fundamental-research/blob/main/','');
    assert.ok(existsSync(path.startsWith('docs/') ? path : 'docs/'+path),path);
  }
  return nodes;
}
test('published PDF coverage reconciles unique files, repeats and the listing screen',()=>{
  const text=readFileSync('docs/coverage-data.js','utf8');
  const match=text.match(/^const archiveGrowth = (.+);\n$/);
  assert.ok(match);
  assert.doesNotMatch(text,/https?:|sha256|\bpath\b|\.pdf|private/i);
  const {base,updated,added,cohort}=JSON.parse(match[1]);
  for(const set of [base,updated]){
    for(const [total,field] of [['files','files'],['bytes','bytes'],['code_years','codes']]){
      assert.equal(set.years.reduce((n,y)=>n+y[field],0),set[total]);
    }
    assert.equal(set.multi,3);
    assert.equal(set.files-set.code_years,set.multi);
    assert.deepEqual(set.years.map(y=>y.year),Array.from({length:11},(_,i)=>2015+i));
  }
  assert.deepEqual(updated.years.slice(0,-1),base.years.slice(0,-1));
  assert.equal(Object.values(added).reduce((n,a)=>n+a,0),updated.files-base.files);
  assert.equal(updated.years.at(-1).five-base.years.at(-1).five,added.long);
  assert.equal(cohort.early+cohort.later+cohort.unknown,updated.years.at(-1).five);
  assert.equal(cohort.unknown,0);
  assert.equal(cohort.distribution.reduce((s,n)=>s+n,0),cohort.early);
  assert.equal(cohort.distribution.reduce((s,n,i)=>s+n*i,0),cohort.missing.reduce((s,n)=>s+n,0));
  const annual=readFileSync('docs/coverage-history.js','utf8').match(/^const annualCounts = (\[.*\]);\s*$/);
  assert.ok(annual);
  const years=JSON.parse(annual[1]);
  assert.equal(years.length,updated.years.length);
  assert.equal(years.reduce((n,row)=>n+row.bytes,0),58675035198);
  for(const [i,row] of years.entries()){
    assert.deepEqual(Object.keys(row).sort(),['bytes','codes','files','five','pairs','ten','year']);
    assert.equal(row.year,2015+i);
    const old=updated.years[i];
    const extra=[0,298,296,298,292][i]??0;
    assert.equal(row.files-old.files,extra);
    assert.equal(row.codes-old.codes,extra);
    if(extra===0) assert.equal(row.bytes,old.bytes);
    for(const [key,span] of [['pairs',2],['five',5],['ten',10]]){
      if(i+1<span) assert.equal(row[key],null);
      else assert.ok(Number.isSafeInteger(row[key]) && row[key]>=old[key] && row[key]<=row.codes);
    }
  }
});
for (const lang of ['en','zh']) {
  test('R&D project links select the intended report pair · '+lang,()=>{
    for(const [id,index] of [['motor',0],['actuator',1],['reducer',2],['unknown',0]]) {
      const n=page('projects',lang,'?project='+id);
      assert.equal(n.project.selectedIndex,index);
      n.metric.selectedIndex=2;
      n.metric.onchange();
      assert.equal(n.project.selectedIndex,index);
      if(id==='actuator') assert.match(n.detail.textContent,/Development → Validation|开发 → 验证/);
    }
  });
  test('the quarterly cash correction reverses Q1 and Q2 rank, with no change to the sum · '+lang,()=>{
    const n=page('coverage',lang,'?code=000926');
    n.show({persisted:false});
    assert.equal(n.cashRevision.scrolled,true);
    assert.equal(n.exampleTable.scrolled,undefined);
    const [original, revised]=n.cashBars.children;
    assert.match(original.children[0].href,/2026-04-29\/1225245158.PDF#page=9$/);
    assert.match(revised.children[0].href,/2026-06-13\/1225367351.PDF#page=8$/);
    for(const [row, amounts] of [[original,[57510639607,10848632586]],[revised,[27460924701,40898347492]]]) {
      const cells=row.children.slice(2);
      assert.deepEqual(cells.map(c=>c.children[0].textContent),lang==='zh'?['一季度','二季度']:['Q1','Q2']);
      const values=cells.map(cell=>Number(cell.children[2].textContent.replace(/[,.]/g,'')));
      assert.deepEqual(values,amounts);
      assert.equal(values[0]+values[1],68359272193);
      assert.equal(row.children[1]['aria-hidden'],'true');
      const [a,b]=row.children[1].children.map(cell=>parseFloat(cell.style.width));
      assert.ok(Math.abs(a+b-100)<1e-8);
      assert.ok(Math.abs(a-100*values[0]/68359272193)<1e-8);
    }
    assert.ok(n.cashSum.textContent.includes('683,592,721.93'));
    assert.ok(n.cashWhy.textContent.includes('300,497,149.06'));
    assert.ok(n.cashNotice.textContent.length>4);
  });
  test('annual history separates endpoints and preserves comparison links · '+lang,()=>{
    const n=page('coverage',lang);
    assert.equal(n.metric.value,'10');
    assert.equal(page('coverage',lang,'?span=bad').metric.value,'10');
    assert.match(n.title.textContent,/299/);
    for(const count of ['1,184','812','299']) assert.ok(n.lead.textContent.includes(count));
    assert.equal(n.date.dateTime,'2026-12-29');
    assert.equal(n.edition.href,'coverage.html?asof=2026-12-27#'+lang);
    assert.equal(n.drill.href,'coverage.html?span=5#'+lang);
    assert.deepEqual(n.totals.children.slice(0,3).map(b=>b.children[0].textContent),['12,642','2,987','12,639']);
    assert.deepEqual(n.bars.children.map(r=>[r.children[0],r.children[2].textContent,r.children[3].textContent]),
      [['2025','299','+299'],['2024','2','+2']]);
    assert.ok(n.bars.children.every(r=>r.title.includes(n.extraKey.textContent)));
    assert.deepEqual(n.partition.children.map(r=>[r.children[0],r.children[1].textContent]),
      [['2016','298'],['2017','296'],['2018','298'],['2019','292']]);
    assert.equal(n.gapBars.children.length,11);
    assert.ok(n.gapBars.children.every(r=>r.title.includes(n.yearChange.textContent)));
    assert.ok(n.sampleNote.textContent.includes('950'));
    assert.equal(n.gapBars.children.reduce((s,r)=>s+Number(r.children[3].textContent),0),1184);
    for(const [metric,old,total] of [['1',11455,12639],['2',8122,9313],['5',2098,3289],['revenue',4677,4677]]) {
      n.metric.value=metric;
      n.metric.onchange();
      const sum=col=>n.bars.children.reduce((s,r)=>s+Number(r.children[col].textContent.replace(/[—,]/g,'')),0);
      assert.equal(sum(2),total);
      assert.equal(sum(2)-sum(3),old);
      assert.equal(n.earlier.hidden,true);
      assert.equal(n.extraKey.hidden,metric==='revenue');
      assert.equal(n.url,'?span='+metric+'#'+lang);
    }
    n.example.value='1'; n.example.onchange();
    assert.equal(n.url,'?span=revenue&code=300503#'+lang);
    assert.equal(n.edition.href,'coverage.html?asof=2026-12-27&span=revenue&code=300503#'+lang);
    assert.equal(n.drill.href,'coverage.html?span=10&code=300503#'+lang);
  });
  test('27 Dec edition · '+lang,()=>{
    assert.equal(page('projects',lang).panel.href,'coverage.html#'+lang);
    const n = page('coverage',lang,'?asof=2026-12-27');
    assert.equal(n.date.dateTime,'2026-12-27');
    assert.equal(n.edition.href,'coverage.html#'+lang);
    assert.equal(n.filings.children.length,5);
    assert.match(n.title.textContent,/549/);
    for(const count of ['1,458','812','263']) assert.ok(n.lead.textContent.includes(count));
    assert.ok(n.reviewLink.href.endsWith(lang==='zh'?'filing-review.zh-CN.md':'filing-review.md'));
    assert.ok(n.reviewLink.textContent.length>5);
    assert.ok(!n.sampleNote.textContent.includes('{'));
    assert.equal(n.reading.href,'reading.html#'+lang);
    for(const count of [196,179,13,43]) assert.ok(n.secondNote.textContent.includes(count));
    assert.deepEqual(n.totals.children.slice(0,3).map(b=>b.children[0].textContent),['11,458','2,987','11,455']);
    assert.match(n.totals.children[3].children[0].textContent,/GiB$/);
    assert.equal(n.decade.href,'decade.html#'+lang);
    assert.equal(n.drill.href,'coverage.html?asof=2026-12-27&span=10#'+lang);
    assert.deepEqual(n.partition.children.map(r=>r.children[1].textContent),['761','34','114','549']);
    assert.deepEqual(n.checks.children.map(r=>r.children[2].textContent),['1660','1563','1721','1721','1720']);
    assert.match(n.answer.textContent,/22.00%/);
    n.example.value='1'; n.example.onchange();
    assert.equal(n.filings.children.length,2);
    assert.equal(n.correction.hidden,false);
    assert.match(n.correction.href,/#page=178$/);
    assert.match(n.answer.textContent,/306,058.75/);
    assert.match(n.filings.children[1].href,/1216659965.PDF#page=9/);
    assert.equal(n.industry.href,'industry.html#'+lang);
    assert.equal(n.scores.children[0].children[2].textContent,"15.568");
    n.experiment.value="original"; n.experiment.onchange();
    assert.equal(n.scores.children[0].children[2].textContent,"15.366");
    assert.equal(n.url,'?asof=2026-12-27&code=300503#'+lang);
    assert.equal(n.bars.children[0].children[2].textContent,'812');
    assert.equal(n.bars.children[0].children[3].textContent,'+549');
    assert.equal(n.bars.children[7].children[2].textContent,'—');
    assert.equal(n.bars.children[6].children[2].textContent,'0');
    assert.equal(n.bars.children[0].children[4].textContent,'1,745');
    assert.equal(n.bars.children[1].children[4].textContent,'2,054');
    assert.equal(n.restKey.hidden,false);
    for(const [metric,old,total] of [['1',9997,11455],['2',7459,8122],['5',1549,2098],['revenue',4677,4677]]) {
      n.metric.value=metric;
      n.metric.onchange();
      const sum=col=>n.bars.children.reduce((s,r)=>s+Number(r.children[col].textContent.replace(/[—,]/g,'')),0);
      assert.equal(sum(2),total);
      assert.equal(sum(2)-sum(3),old);
      assert.equal(n.extraKey.hidden,metric==='revenue');
      assert.equal(n.url,'?asof=2026-12-27&span='+metric+'&code=300503#'+lang);
    }
  });
  test('ten-year coverage separates short histories, zero and unfilled years · '+lang,()=>{
    const n=page('coverage',lang,'?asof=2026-12-27&span=10');
    assert.equal(n.earlier.hidden,false);
    assert.equal(n.drill.href,'coverage.html?asof=2026-12-27&span=5#'+lang);
    assert.deepEqual(n.bars.children.map(r=>r.children[0]),['2025','2024']);
    assert.deepEqual(n.bars.children.map(r=>r.children[2].textContent),['0','0']);
    assert.ok(n.bars.children.every(r=>r.children[1].children.every(b=>b.style.width==='0%')));
    assert.deepEqual(n.gapBars.children.map(r=>r.children[2].textContent),['489','12','3','3','1']);
    assert.ok(n.gapBars.children.every(r=>r.title.includes(n.yearChange.textContent)));
    assert.deepEqual(n.partition.children.map(r=>r.children[1].textContent),['18','472','169']);
    assert.equal(n.gapBars.children.reduce((s,r)=>s+Number(r.children[3].textContent),0),2787);
    assert.ok(n.sampleNote.textContent.includes('153'));
    assert.ok(n.sampleNote.textContent.includes('659'));
    assert.ok(n.sampleNote.textContent.includes('2,787'));
    assert.ok(n.gapTitle.textContent.includes('659'));
    assert.ok(n.unit.textContent.includes('659'));
    n.metric.value='2';n.metric.onchange();
    assert.equal(n.earlier.hidden,true);
    assert.equal(n.bars.children[0].children[2].textContent,'950');
    assert.equal(page('coverage',lang,'?asof=2026-12-27&span=bad').metric.value,'5');
  });
  test('relationship filter '+lang,()=>{
    const n=page('industry',lang);
    n.sourceYear.value='2021';
    n.sourceYear.onchange();
    assert.equal(n.routes.children.filter(b=>!b.hidden).length,1);
    assert.equal(n.sources.children.length,1);
    n.sourceYear.value='';
    n.sourceYear.onchange();
    for (const [value,count] of [['2330',4],['KFMI',3],['688126',1],['三星电子',1],['688981',1],['688082',1],['xxx',0],['',9]]) {
      n.search.value=value;
      n.search.oninput();
      assert.equal(n.routes.children.filter(b=>!b.hidden).length,count);
      assert.equal(n.relation.hidden,!count);
      if (value==='688082') assert.match(n.sources.children[0].href,/#page=433$/);
    }
  });
}

test('Network issuer links open the corresponding annual figures',()=>{
  for (const [id,growth] of [['300666','38.57'],['688213','108.87'],['688082','44.48'],['688126','6.18'],['600481','-43.68']]) {
    for (const lang of ['en','zh']) {
      const n=page('coverage',lang,'?code='+id);
      n.show({persisted:true});
      assert.ok(!n.exampleTable.scrolled);
      n.show({persisted:false});
      assert.ok(n.exampleTable.scrolled);
      assert.ok(n.answer.textContent.endsWith(growth+'%'),id);
      assert.equal(n.filings.children.length,2);
      assert.ok(n.correction.hidden);
    }
  }
});

for (const lang of ['en','zh']) {
  test('Decade, operating results only · '+lang,()=>{
    for(const [study,total] of [['cash','34,267'],['rd','20,598']]) {
      const n=page('decade',lang,'?study='+study);
      assert.equal(n.chart.children.length,10);
      assert.equal(n.metrics.children[0].children[0].textContent,total);
      assert.equal(n.diagnostics.children.length,0);
      assert.equal(n.markets.children.length,3);
      n.chart.children.at(-1).onclick();
      assert.equal(n.focusYear.textContent,'FY 2025');
      assert.equal(n.chart.children.at(-1).children.at(-1).textContent,'—');
    }
    const snapshot=readFileSync('docs/decade-data.js','utf8');
    assert.doesNotMatch(snapshot,/prices|spread|stress|symbol|adverse|sha256|ts_code/);
  });
}
