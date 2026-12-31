import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';

const read=name=>readFileSync(new URL('../docs/'+name,import.meta.url),'utf8');
const version=name=>name+'?v='+createHash('sha256').update(read(name)).digest('hex').slice(0,12);

const spread=['spread-data','spread-model','spread-copy','spread-chart'];
const peers=['pair-data','pair-model','pair-copy','pair-chart'];
const shortlist=['rd-selection-copy','rd-selection-model','rd-selection-chart','rd-selection-data'];
const stock=['inventory-copy','inventory-model','inventory-data'];
// edition.mjs also reads the original Korean forecast for the home page.
const koreanForecast=['kr-model','kr-evidence'];
const editions={
  index:['home','edition',...peers,...spread,...shortlist,...koreanForecast,...stock,'inventory-plot'],
  inventory:['inventory',...stock,'inventory-timing','inventory-results','inventory-plot'],
  'inventory-mix':['inventory-mix',...stock,'inventory-mix-model','inventory-mix-copy','inventory-notes'],
  'profit-spreads':['profit-spreads','pair-data','pair-model',...spread],
  'profit-pairs':['profit-pairs',...peers,'spread-data','spread-model','spread-copy','us-verification','us-pair-data'],
  'rd-selection':['rd-selection',...shortlist],
  'cash-forecast':['cash-forecast','cash-study','cash-forecast-copy','cash-results','cash-replay','sec-joint-data'],
  'kr-cash':['kr-cash','kr-copy',...koreanForecast,'kr-annual','kr-annual-data'],
  'rd-screen':['rd-screen','rd-screen-copy','rd-screen-data','rd-pages-data','rd-screen-model'],
  'jp-reviews':['jp-reviews','jp-reviews-copy','jp-reviews-model','jp-reviews-data'],
  'jp-ledger':['jp-ledger','jp-copy','jp-evidence','jp-model']
};

// Manual refresh for the static site. No writes during test discovery or normal runs.
const write=process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url&&
  process.argv.length===3&&process.argv[2]==='--write';
const styles=(page,entry)=>page==='index'?[entry,'rd-selection','pair-chart','spread-chart','inventory-plot']:
  page==='inventory'?[entry,'inventory-timing','inventory-plot']:
  page==='profit-spreads'?[entry,'spread-chart','profit-ranks']:
  page==='profit-pairs'?[entry,'pair-chart','profit-ranks']:[entry];
function refresh(page,entry,imports){
  const source=read(page+'.html');
  const nav='<script type="module" src="navigation.mjs';
  const map='<script type="importmap">'+JSON.stringify({imports})+'</script>';
  // Only replace the compact map owned here. Preserve other scripts and reject ambiguous input.
  let html=source.replace(/<script type="importmap">\{"imports":\{"\.\/library\.mjs":[^\n<]+\}\}<\/script>\n  /,'');
  assert.ok(!html.includes('type="importmap"')&&html.includes(nav),page);
  html=html.replace(nav,map+'\n  '+nav);
  const assets=[['src','navigation','mjs'],['src',entry,'mjs'],
    ...styles(page,entry).map(id=>['href',id,'css'])];
  for(const [attr,name,ext] of assets){
    const pattern=new RegExp(attr+'="'+name+'\\.'+ext+'(?:\\?v=[a-f0-9]{12})?"','g');
    assert.equal(html.match(pattern)?.length,1,page+' '+name);
    html=html.replace(pattern,attr+'="'+version(name+'.'+ext)+'"');
  }
  if(html!==source)writeFileSync(new URL('../docs/'+page+'.html',import.meta.url),html);
}

// A fresh module once read an old cached library, leaving the directory empty.
// The browser resolves import maps before loading module imports. Script tags need a version of their own.
for(const [page,[entry,...helpers]] of Object.entries(editions)){
  const specifiers=['library',...helpers].map(name=>'./'+name+'.mjs');
  const imports=Object.fromEntries(specifiers.map(key=>[key,version(key)]));
  if(write)refresh(page,entry,imports);
  test('A returning reader gets one topic catalog and compatible imports on '+page,()=>{
    const html=read(page+'.html');
    assert.equal(html.match(/type="importmap"/g)?.length,1);
    const block=html.match(/<script type="importmap">([\s\S]*?)<\/script>/);
    assert.ok(block&&block.index<html.indexOf('<script type="module"'),'Map must precede module scripts');
    assert.deepEqual(JSON.parse(block[1]),{imports});
    for(const name of styles(page,entry)){
      const target=version(name+'.css');
      assert.ok(html.includes('<link rel="stylesheet" href="'+target+'">'),target);
    }
    for(const name of ['navigation',entry]){
      const target=version(name+'.mjs');
      assert.ok(html.includes('<script type="module" src="'+target+'"></script>'),target);
    }
    for(const [key,value] of Object.entries(imports)){
      const base='https://example.org/atlas/';
      assert.equal(new URL(key,base).pathname,new URL(value,base).pathname);
      assert.notEqual(new URL(value,base).href,new URL(key,base).href);
    }
  });
}
