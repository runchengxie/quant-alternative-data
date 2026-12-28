import {el} from './growth-plot.mjs';
import {player} from './playback.mjs';
import {topic} from './library.mjs';
import {issuerName,inventoryLink,manufacturers} from './rd-companies.mjs';
import {fmt,money} from './inventory-model.mjs';
import {copy as parent} from './inventory-copy.mjs';
import {selection,sync,compare,read,screens,cases,closes,business,include} from './inventory-mix-model.mjs';
import {copy} from './inventory-mix-copy.mjs';

const $=id=>document.getElementById(id);
const state=selection(new URLSearchParams(location.search));
const a=(txt,href)=>{const e=el('a',txt);e.href=href;return e};
const related=k=>{const p=topic(k,lang);return a(p.name+(p.external?' ↗':' →'),p.href)};
let t,lang;
const name=id=>issuerName(id,lang);
const signed=v=>(v<0?'−':v>0?'+':'')+money(Math.abs(v),lang);
const normal=v=>v===undefined?'—':money(v,lang);
const page=(url,p,key='')=>a((key?key+' ':'')+t.page(p),url+'#page='+p);
const playback=player({
  frames:()=>closes,current:()=>state.year,show:year=>update({year}),
  status:running=>{
    $('play').textContent=running?t.pause:t.play;
    $('play').setAttribute('aria-pressed',String(running));
    $('result').setAttribute('aria-live',running?'off':'polite');
  }
});

function table(id,labels) {
  const header=el('tr'),head=el('thead'),body=el('tbody');
  for(const label of labels) {
    const th=el('th',label);
    th.scope='col';
    header.append(th);
  }
  head.append(header);
  $(id).replaceChildren(head,body);
  return (label,...values)=>{
    const row=el('tr'), th=el('th');
    th.scope='row';
    th.append(label);
    row.append(th);
    for(const [i,value] of values.entries()){
      const td=el('td');
      td.dataset.label=labels[i+1];
      td.append(value);
      row.append(td);
    }
    body.append(row);
    return row;
  };
}

function pieces({id,year,entries,unit,mix:m,previous:p}) {
  $('changes').textContent=name(id)+' · '+(entries.length?t.period(year-1,year):year)+' · '+parent[lang].unit[unit];
  if(entries.length) {
    $('bars').replaceChildren(...entries.map(({key,amount,width})=>{
      const row=el('div'),track=el('span'),bar=el('i',undefined,amount<0?'fall':'rise');
      bar.style.width=width+'%';
      track.append(bar);
      row.append(el('span',t.pieces[key]),track,el('b',signed(amount)));
      return row;
    }));
  } else $('bars').replaceChildren(el('p',p?t.crossed:t.phase.first,'muted'));
  const total=el('b',entries.length?signed(m.delta_total):normal(m.total));
  $('annualTotal').replaceChildren(el('span',entries.length?t.movement:t.total),total);
  $('scope').textContent=(entries.length?t.scale+' ':'')+t.scope[id];
  const labels=[t.annual];
  if(entries.length)labels.push(year-1);
  labels.push(year);
  const row=table('ledger',labels);
  for(const key of [...Object.keys(t.pieces),'total']) {
    if(m[key]===undefined||key==='rounding'&&id!=='nintendo')continue;
    const amount=r=>normal(key==='allowance'?-r[key]:r[key]);
    const label=key==='total'?t.total:t.pieces[key];
    if(entries.length)row(label,amount(p),amount(m));
    else row(label,amount(m));
  }
}

function detail({year,id,mix:m,filing:f,source}) {
  const result=$('result');
  result.replaceChildren(el('h3',name(id)+' · '+year));
  if(f.phase==='paired'){
    const next=el('span',fmt(f.growth,2,true)+'%','difference');
    result.append(next,el('div',t.groups[0]+' · '+(year+1)),
      el('p',t.groups[1]+' '+fmt(f.margin_change,2,true)+parent[lang].pp));
    result.append(el('strong',include(m,state.screen)?t.larger[m.larger]:t.noBuild));
  } else result.append(el('p',t.phase[f.phase]));
  if(m.charge_page) {
    const list=el('dl');
    list.append(el('dt',m.allowance?t.provision:t.charge),el('dd',m.charge?normal(m.charge):t.dash));
    if(m.allowance)list.append(el('dt',t.transfer),el('dd',normal(m.transfer)),
      el('dt',t.allowance),el('dd',normal(m.allowance)));
    result.append(list);
  }
  if(f.phase==='paired')result.append(a(t.detail,inventoryLink(id,lang,year)));
  const sources=$('source');
  sources.replaceChildren(el('span',(m.url?t.earlier:t.released)+' · '+(m.dated??f.published)),
    page(source,m.page,t.note));
  if(m.charge_page&&m.charge_page!==m.page)sources.append(page(source,m.charge_page,t.cost));
  if(m.url)sources.append(page(f.url,f.inventoryPage,t.released+' · '+f.published));
}

function comparison() {
  const add=table('counts',t.columns);
  const examples=$('examples');
  examples.replaceChildren();
  for(const [i,screen] of screens.entries()){
    const [finished,inputs,tied]=cases(screen),btn=el('button',t.screens[i]);
    const active=state.screen===screen;
    btn.setAttribute('aria-pressed',String(active));
    btn.onclick=()=>{
      playback.pause();
      update({screen});
      $('counts').querySelector('[aria-pressed=true]').focus({preventScroll:true});
    };
    const count=g=>g.hits+' / '+g.total;
    const row=add(btn,count(finished),count(inputs));
    if(!active)continue;
    row.className='current';
    examples.append(el('p',t.examples,'muted'));
    for(const g of [finished,inputs,tied]){
      if(g.total===0)continue;
      const list=el('div');
      list.append(el('h3',t.larger[g.key]));
      for(const {id,year,mix,filing} of g.items) {
        const ok=mix.outcome==='both';
        const label=name(id)+' '+year;
        const button=el('button',label+(ok?' ✓':' ×'));
        button.setAttribute('aria-pressed',String(state.id===id&&state.year===year));
        const title=label+' · '+(ok?t.hit:t.miss)+' · '+t.groups[0]+' '+fmt(filing.growth,2,true)
          +'% · '+t.groups[1]+' '+fmt(filing.margin_change,2,true)+parent[lang].pp;
        button.setAttribute('aria-label',title);
        button.title=title;
        button.onclick=()=>{
          playback.pause();
          update({id,year});
          $('examples').querySelector('[aria-pressed=true]').focus({preventScroll:true});
        };
        list.append(button);
      }
      examples.append(list);
    }
  }
  $('read').textContent=name(state.id)+' '+state.year+' · '+t.read;
}

function activity() {
  const add=table('bridge',[t.bridge[0],'2023 → 24','2024 → 25']);
  const years=[business(2023),business(2024)];
  for(const [i,key] of ['systems','other','sales','percent'].entries()){
    add(t.bridge[i+1],...years.map(r=>key==='percent'?r[key]+'%':signed(r[key])));
  }
  $('discussion').replaceChildren(...[2024,2025].map(y=>page(read('advantest',y).filing.url,y===2024?48:46,y)));
  const line=table('backlog',t.backlog);
  for(const y of closes){
    const {mix:m,source}=read('advantest',y);
    const refs=el('span');
    for(const p of new Set([m.orders_page,m.sales_page,m.charge_page]))refs.append(page(source,p));
    const b=el('button',y);
    b.setAttribute('aria-label',t.record+' '+y+' · '+name('advantest'));
    b.onclick=()=>{playback.pause();update({id:'advantest',year:y});inspect()};
    line(b,normal(m.orders),normal(m.backlog),normal(m.systems),normal(m.charge),refs);
  }
}

function inspect() {
  playback.pause();
  $('chart').focus({preventScroll:true});
  $('chart').scrollIntoView({block:'start'});
}
function update(patch) {
  Object.assign(state,patch);
  const url=new URL(location.href);
  sync(url.searchParams,state);
  if(location.href!==url.href)history.replaceState(null,'',url);
  $('firm').value=state.id;
  $('current').textContent=state.year;
  $('scrub').value=state.year;
  const data=compare(state.id,state.year);
  pieces(data);
  detail(data);
  comparison();
}

function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  playback.pause();
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const id of ['rubric','title','answer','chart','test','question','rule','contrast','sensitivity',
    'uncertainty','business','engine','explain','management','history','orders','orderNote','quantities'])
    $(id).textContent=t[id];
  $('chart').tabIndex=-1;
  $('firm').replaceChildren(...manufacturers.map(id=>new Option(name(id),id)));
  $('firm').setAttribute('aria-label',t.choose);
  $('firm').onchange=e=>{playback.pause();update({id:e.target.value})};
  $('play').onclick=playback.toggle;
  $('scrub').setAttribute('aria-label',t.scrub);
  $('scrub').oninput=e=>playback.seek(+e.target.value);
  $('read').onclick=inspect;
  $('methods').replaceChildren(related('mixMethods'),related('inventoryMethods'));
  document.querySelector('.pages').replaceChildren(...['inventory','cashCases','spending','overview'].map(related));
  activity();
  update({});
}
window.addEventListener('hashchange',render);
for(const e of ['pagehide','beforeprint'])window.addEventListener(e,playback.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)playback.pause()});
render();
