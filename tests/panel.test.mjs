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
  const data = name==='decade' ? readFileSync('docs/decade-data.js','utf8') : '';
  runInNewContext(data+script,{document,URLSearchParams,location:{search,hash:'#'+lang},window:{},Option:Element,renderAppearance(){}});
  for (const node of Object.values(nodes)) if (node.href) {
    if (node === nodes.correction) {
      assert.equal(node.href,"https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=178");
      continue;
    }
    const path = node.href.split('#')[0].replace('https://github.com/runchengxie/quant-alternative-data/blob/main/','');
    assert.ok(existsSync(path.startsWith('docs/') ? path : 'docs/'+path),path);
  }
  return nodes;
}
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
  test('coverage '+lang,()=>{
    assert.equal(page('projects',lang).panel.href,'coverage.html#'+lang);
    const n = page('coverage',lang);
    assert.equal(n.filings.children.length,5);
    assert.equal(n.reading.href,'reading.html#'+lang);
    for(const count of [179,13,47]) assert.ok(n.secondNote.textContent.includes(count));
    assert.equal(n.totals.children[0].children[0].textContent,'10,000');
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
    assert.equal(n.bars.children.at(-1).children[2].textContent,'263');
    for (const [metric,total] of [['1',9997],['2',7459],['3',1549],['4',4677]]) {
      n.metric.value=metric;
      n.metric.onchange();
      assert.equal(n.bars.children.reduce((s,r)=>s+Number(r.children[2].textContent),0),total);
    }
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
