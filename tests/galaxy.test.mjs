import test from 'node:test';
import assert from 'node:assert/strict';
import {nodes, active, adjacent, reports, evidence} from '../docs/galaxy-model.mjs';
import {Euler, Vector3} from '../docs/vendor/three-math.js';

test('Each edge has a named issuer, year and source page', () => {
  const ids=new Set(nodes.map(n=>n.id));
  assert.equal(ids.size,22);
  for (const lang of ["en","zh"]) assert.equal(new Set(nodes.map(n=>n[lang])).size,22);
  assert.equal(reports.length,20);
  assert.equal(evidence.length,99);
  assert.equal(new Set(reports.map(r=>r.sha)).size,20);
  for (const r of reports) {
    assert.ok(Number.isFinite(Date.parse(r.firstSeen??r.received)));
    assert.match(r.sha,/^[a-f0-9]{64}$/);
    assert.match(r.url,/^https:\/\/static\.cninfo\.com\.cn\/finalpage\/\d{4}-\d{2}-\d{2}\/\d+\.PDF$/);
    assert.ok(Number.isInteger(r.page) && r.page>0);
  }
  for (const year of [0,2020,2021,2022,2023,2024,2025]) {
    const edges=active(year);
    assert.equal(new Set(edges.map(([a,b])=>a+'>'+b)).size,edges.length);
    for (const [a,b,refs] of edges) {
      assert.ok(ids.has(a) && ids.has(b) && a!==b);
      assert.ok(refs.every(r=>(!year || r.year===year) && [a,b].includes(r.code)));
      assert.ok(adjacent(a,year).some(link=>link.id===b && !link.upstream));
      assert.ok(adjacent(b,year).some(link=>link.id===a && link.upstream));
    }
  }
});

test('Only explicitly reported years and supply directions appear', () => {
  assert.deepEqual([0,2020,2021,2022,2023,2024,2025].map(year=>active(year).length),[25,11,16,24,23,24,1]);
  assert.deepEqual(active(2025)[0].slice(0,2),['300666','tsmc']);
  assert.ok(adjacent('688213',2024).every(link=>link.upstream));
  assert.equal(adjacent('688082',2025).length,0);
  assert.ok(!nodes.some(n=>n.id==='688120'));
});

test('The local Three.js build rotates across the depth axis', () => {
  const p=new Vector3(1,0,0).applyEuler(new Euler(0,Math.PI/2,0,'YXZ'));
  assert.ok(Math.abs(p.z+1)<1e-10);
});

import {sectors, network} from '../docs/sector-reports.mjs';

test('FY2024 customer lists retain each supplier and its source page', () => {
  assert.equal(new Set(sectors.map(s=>s.id)).size,9);
  const rows=sectors.flatMap(s=>s.rows);
  assert.equal(rows.length,11);
  for (const key of ['url','sha']) assert.equal(new Set([...reports,...rows].map(r=>r[key])).size,31);
  let count=0;
  for (const sector of sectors) {
    const {nodes,active}=network(sector);
    const links=active(2024);
    const ids=new Map(nodes.map(n=>[n.id,n]));
    assert.equal(ids.size,nodes.length);
    for (const n of nodes) assert.ok(n.en && n.zh && [n.x,n.y,n.z].every(Number.isFinite));
    assert.equal(new Set(links.map(([a,b])=>a+'>'+b)).size,links.length);
    for (const [supplier,buyer,[r]] of links) {
      assert.equal(r.code,supplier);
      assert.equal(ids.get(supplier).group,0);
      assert.equal(ids.get(buyer).group,1);
      assert.ok(r.customers.some(([zh,en])=>zh===ids.get(buyer).zh && en===ids.get(buyer).en));
      assert.equal(r.year,2024);
      assert.match(r.sha,/^[a-f0-9]{64}$/);
      assert.ok(Number.isFinite(Date.parse(r.firstSeen??r.received)));
      assert.match(r.url,/^https:\/\/static\.cninfo\.com\.cn\/finalpage\/2025-\d{2}-\d{2}\/\d+\.PDF$/);
      assert.ok(Number.isInteger(r.page) && r.page>0);
    }
    count+=links.length;
  }
  assert.equal(count,82);
  const battery=network(sectors.find(s=>s.id==='battery'));
  assert.deepEqual(battery.active(2024).filter(([,b])=>b==='battery-宁德时代')
    .map(([a,,[r]])=>[a,r.page]),[['300568',36],['002850',13]]);
});

test('Keep annual citations separate, including gaps in issuer coverage',()=>{
  const views=sectors.map(network);
  const rows=views.flatMap(v=>v.reports);
  assert.equal(rows.length,55);
  assert.equal(new Set(rows.map(r=>r.code+'-'+r.year)).size,55);
  assert.equal(new Set([...rows,...reports].map(r=>r.sha)).size,75);
  assert.equal(new Set([...rows,...reports].map(r=>r.url)).size,75);
  for (const r of rows) {
    assert.ok(r.page>0 && Number.isInteger(r.page));
    assert.match(r.sha,/^[a-f0-9]{64}$/);
    assert.match(r.url,/^https:\/\/static\.cninfo\.com\.cn\/finalpage\/\d{4}-\d\d-\d\d\/\d+\.PDF$/);
    assert.equal(Number(r.url.split('/')[4].slice(0,4)),r.year+1);
    assert.ok(Number.isFinite(Date.parse(r.firstSeen??r.received)));
    assert.ok(r.customers.every(([zh,en])=>zh && en));
  }
  for (const v of views) {
    for (const [a,b,refs] of v.active(0)) {
      assert.equal(new Set(refs.map(r=>r.year)).size,refs.length);
      for (const year of [2020,2021,2022,2023,2024,2025]) {
        const match=v.active(year).find(([x,y])=>x===a && y===b);
        assert.deepEqual(match?.[2]||[],refs.filter(r=>r.year===year));
      }
    }
  }
  const battery=network(sectors.find(s=>s.id==='battery'));
  assert.deepEqual([...new Set(battery.active(2025).map(([a])=>a))],['002850']);
  assert.equal(network(sectors.find(s=>s.id==='medical')).active(2025).length,0);
  assert.equal(views.flatMap(v=>v.active(0)).length,90);
  assert.equal(views.flatMap(v=>v.active(0)).flatMap(e=>e[2]).length,359);
});

import {player} from '../docs/playback.mjs';

test('Play skips overview and gaps, stops at last report, replays and cancels on seek',()=>{
  let year=0, running=false, handle=0;
  const timers=new Map();
  const clock={
    setTimeout(fn,delay) {
      assert.ok(delay>0);
      timers.set(++handle,fn);
      return handle;
    },
    clearTimeout(id) { timers.delete(id); }
  };
  function tick() {
    assert.equal(timers.size,1);
    const [[id,fn]]=timers;
    timers.delete(id);
    fn();
  }
  const control=player({frames:()=>[2022,2024,2025],current:()=>year,
    show:y=>{year=y},status:value=>{running=value},clock});
  control.toggle();
  assert.deepEqual([year,running],[2022,true]);
  tick();
  assert.equal(year,2024);
  control.toggle();
  assert.deepEqual([year,running,timers.size],[2024,false,0]);
  control.toggle();
  tick();
  assert.deepEqual([year,running,timers.size],[2025,false,0]);
  control.toggle();
  assert.equal(year,2022);
  control.seek(2024);
  assert.deepEqual([year,running,timers.size],[2024,false,0]);
  control.toggle();
  control.pause();
  assert.equal(timers.size,0);
  control.seek(2023);
  control.toggle();
  assert.deepEqual([year,running],[2024,true]);
  tick();
  assert.deepEqual([year,running,timers.size],[2025,false,0]);
});

import {compare} from '../docs/disclosure-changes.mjs';

test('Contrast successive fiscal years without treating coverage gaps as lost sales',()=>{
  const battery=network(sectors.find(s=>s.id==='battery'));
  assert.equal(compare(battery,0),null);
  assert.equal(compare(battery,2020),null);
  assert.equal(compare(battery,2022).status.get('300568>battery-宁德时代'),'unpaired');
  const early=compare(battery,2023);
  assert.deepEqual(early.absent.map(e=>[e.kind,e.b,e.refs[0].page]),[['unlisted','battery-蜂巢能源',18]]);
  const full=compare(battery,2024);
  assert.equal(full.status.get('002850>battery-蜂巢能源'),'returned');
  assert.equal(full.status.get('002850>battery-广汽集团'),'returned');
  assert.equal(full.status.get('300568>battery-宁德时代'),'continued');
  const partial=compare(battery,2025);
  assert.equal(partial.absent.length,8);
  assert.ok(partial.absent.every(e=>e.kind==='missingReport' && e.refs[0].page===36));
  assert.ok([...partial.status.values()].every(k=>k==='continued'));
  const chip=compare({reports,active},2024);
  assert.equal(chip.status.get('600481>tsmc'),'unpaired');
  assert.equal(chip.status.get('tsmc>688213'),'continued');
});

test('The prior GAC disclosure changes how we describe a 2024 reference',()=>{
  const battery=network(sectors.find(s=>s.id==='battery'));
  const pair=battery.active(0).find(([a,b])=>a==='002850' && b==='battery-广汽集团');
  assert.deepEqual(pair[2].map(r=>r.year),[2020,2021,2024,2025]);
  assert.equal(compare(battery,2024).status.get('002850>battery-广汽集团'),'returned');
});

test('A project reference to TSMC does not create another supply link',()=>{
  assert.deepEqual(adjacent('600481',0).map(n=>n.id).sort(),['ap','tsmc']);
  for(const year of [2020,2021,2023]) assert.deepEqual(adjacent('600481',year),[]);
  assert.deepEqual(adjacent('600481',2022).map(n=>n.id),['ap']);
  assert.deepEqual(adjacent('600481',2024).map(n=>n.id),['tsmc']);
});

import {industries} from '../docs/library.mjs';
import {selection,caseSources,disclosures,fiscalYears} from '../docs/network-ledger.mjs';
import {printedName} from '../docs/network-notes.mjs';
import {place} from '../docs/plot-labels.mjs';

test('A missing year or issuer cannot substitute a different period or firm',()=>{
  const medicine=industries.find(s=>s.id==='medicine').view;
  const blank=selection(medicine,2021,'688202');
  assert.equal(blank.edges.length,0);
  assert.equal(blank.sample.length,0);
  assert.equal(blank.selected,'688202');
  const chips=industries[0].view;
  const old=selection(chips,2023,'600481');
  assert.equal(old.selected,'600481');
  assert.equal(old.shown.has('600481'),false);
  assert.equal(old.sample.find(r=>r.code==='600481').page,14);
  assert.equal(selection(chips,2024,old.selected).shown.has(old.selected),true);
  assert.equal(selection(chips,2025,'bogus').selected,'tsmc');
  assert.equal(compare(chips,2023).absent.find(e=>e.b==='ap').kind,'notPlotted');
  assert.equal(compare(chips,2024).status.get('600481>tsmc'),'unpaired');
});

test('Report cells count evidence once and keep three background pages distinct from gaps',()=>{
  const rows=industries.flatMap(disclosures);
  assert.equal(new Set(rows.map(r=>r.issuer.id)).size,16);
  assert.equal(rows.length,16);
  const cells=rows.flatMap(r=>r.cells);
  assert.equal(cells.filter(c=>!c).length,18);
  assert.equal(cells.filter(c=>c&&!c.count).length,3);
  const sources=cells.filter(Boolean).map(c=>c.row);
  for(const key of ['sha','url']) assert.equal(new Set(sources.map(r=>r[key])).size,78);
  assert.equal(sources.filter(r=>r.firstSeen && !r.received).length,1);
  assert.equal(sources.filter(r=>r.received && !r.firstSeen).length,77);
  for(const r of sources) {
    assert.ok(Number.isFinite(Date.parse(r.firstSeen??r.received)));
    assert.match(r.sha,/^[a-f0-9]{64}$/);
    assert.ok(Number.isInteger(r.page) && r.page>0);
  }
  for(const {sector,issuer,cells} of rows) {
    for(const [i,c] of cells.entries()) {
      const refs=sector.view.active(fiscalYears[i]).flatMap(edge=>edge[2]).filter(r=>r.code===issuer.id);
      assert.equal(c?.count??0,refs.length);
      assert.ok(refs.every(r=>r.sha===c.row.sha && r.page===c.row.page));
      if(c) assert.deepEqual([c.row.code,c.row.year],[issuer.id,fiscalYears[i]]);
    }
  }
  assert.deepEqual(fiscalYears.map((y,i)=>rows.filter(r=>r.cells[i]).length),[12,13,16,16,16,5]);
  assert.deepEqual(fiscalYears.map((y,i)=>rows.reduce((sum,r)=>sum+(r.cells[i]?.count??0),0)),[58,69,96,95,106,34]);
});

test('Every industry has a bilingual note and actual page links for its issuer',()=>{
  assert.equal(industries.length,10);
  for(const s of industries) {
    const {issuer,note,pages}=caseSources(s);
    assert.equal(issuer.id,note.code);
    assert.deepEqual(pages.map(r=>r.year),note.years);
    assert.ok(pages.length>=2 && pages.every(r=>r.code===note.code && r.page>0));
    for(const lang of ['zh','en']) assert.ok(note[lang].length===2 && note[lang].every(Boolean));
  }
  assert.equal(printedName({code:'002850',year:2024},'宁德时代'),'CATL');
  assert.equal(printedName({code:'002850',year:2025},'宁德时代'),'宁德时代');
  assert.equal(printedName({code:'688126',year:2020},'联华电子'),'台联电');
  assert.equal(printedName({code:'688126',year:2022},'联华电子'),'联电');
  assert.equal(printedName({code:'300666',year:2022},'联华电子'),'联华电子');
});

test('Keep the chosen label in view and avoid colliding text on desktop and mobile',()=>{
  for(const {view} of industries) {
    const points=view.nodes.map(n=>({...n,r:7}));
    for(const p of points) for(const [font,lang] of [[16,'en'],[28,'en'],[28,'zh']]) {
      const boxes=place(points,p.id,new Set(),n=>n[lang].length*font*(lang==='en'?.58:1),font);
      assert.ok(boxes.has(p.id),p.id+' '+lang);
      for(const a of boxes.values()) {
        assert.ok(a.x>=-370 && a.y>=-285 && a.x+a.w<=370 && a.y+a.h<=285);
        for(const b of boxes.values()) if(a!==b) {
          assert.ok(a.x+a.w<=b.x||b.x+b.w<=a.x||a.y+a.h<=b.y||b.y+b.h<=a.y);
        }
      }
    }
  }
});
