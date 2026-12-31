import {inventory,view,sync,windowFor,category,cohort,years,firms,bases,fmt,money,original} from './inventory-model.mjs';
import {drawPlot} from './inventory-plot.mjs';
import {drawTiming,endpoint} from './inventory-timing.mjs';
import {inventoryResults} from './inventory-results.mjs';
import {copy} from './inventory-copy.mjs';
import {issuerName,reportsLink,caseLink} from './rd-companies.mjs';
import {choices,el} from './growth-plot.mjs';
import {topic} from './library.mjs';
import {player} from './playback.mjs';

const $=id=>document.getElementById(id);
const state=view(new URLSearchParams(location.search));
let sourceYear=endpoint(new URLSearchParams(location.search).get('paper'));
let t,lang;
function link(text,href) {
  const a=el('a',text);
  a.href=href;
  return a;
}
function related(k) {
  const entry=topic(k,lang);
  return link(entry.name+(entry.external?' ↗':' →'),entry.href);
}
const name=id=>issuerName(id,lang);
const caption=(id,year)=>name(id)+' · '+year+' → '+(year+1);
const growth=r=>fmt(r.growth,2,true)+'%';
const shift=r=>fmt(r.margin_change,2,true)+t.pp;
const change=r=>t.sales+' '+growth(r)+' · '+t.margin+' '+shift(r);

const playback=player({
  frames:()=>years,current:()=>state.year,
  show:year=>set({year}),
  status:running=>{
    $('play').textContent=running?t.pause:t.play;
    $('play').setAttribute('aria-pressed',String(running));
    for(const key of ['result','chosen','timingDetail'])$(key).setAttribute('aria-live',running?'off':'polite');
  }
});

function explain() {
  const {id,year}=state,{previous:p,row:r,next}=windowFor(id,year);
  const panel=$('result'),heading=el('h3',caption(id,year));
  panel.replaceChildren(heading);
  if(r.phase==='policy') {
    panel.append(el('strong',t.policy),el('p',t.policyText));
    const note=r.note?r:next;
    panel.append(link(t.note+' ↗',note.url+'#page='+note.note.page));
    return;
  }
  const list=el('dl');
  const entry=(key,value)=>list.append(el('dt',key),el('dd',value));
  const primary=state.metric==='sales';
  panel.append(el('span',primary?growth(r):shift(r),'difference'),
    el('div',primary?t.sales:t.margin),list);
  entry(primary?t.margin:t.sales,primary?shift(r):growth(r));
  entry(t.amountChange,fmt(100*(r.stock-p.stock)/p.stock,1,true)+'%');
  entry(t.costDays,fmt(p.days)+' → '+fmt(r.days));
  entry(t.avgDays,r.average_up===undefined?'…':fmt(p.average)+' → '+fmt(r.average));
  if(r.average_up!==undefined&&r.average_up!==(r.group==='both'||r.group==='days'))
    panel.append(el('p',t.flip));
  const release=inventoryResults[id].rows.find(d=>d.end===r.end);
  panel.append(el('p',t.date(release.dated,r.published,next.end)));
  const pages=el('div',undefined,'sources');
  pages.append(link(year+' · '+t.stock+' ↗',original(r,'inventoryPage')),
    link((year+1)+' · '+t.revenue+' ↗',original(next,'incomePage')));
  panel.append(pages);
}

function tableHead(table,labels) {
  const head=el('thead'), row=el('tr'), body=el('tbody');
  for(const label of labels) {
    const cell=el('th',label);
    cell.scope='col';
    row.append(cell);
  }
  head.append(row);
  table.replaceChildren(head,body);
  return body;
}

function sign(n) {
  return n>0?'+':n<0?'−':'=';
}

function grid() {
  const {id,year,basis}=state;
  const data=cohort(basis);
  const controls=choices(bases.map((k,i)=>[k,t.bases[i]]),basis,t.basis,value=>{
    playback.pause();
    set({basis:value});
    $('scope-filter').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  });
  $('scope-filter').replaceChildren(controls);
  const body=tableHead($('cases'),[t.initial,...years]);
  for(const firm of firms) {
    const row=el('tr'), head=el('th',name(firm));
    head.scope='row';
    row.append(head);
    for(const r of data.rows.filter(x=>x.id===firm)) {
      const active=r.year===year&&r.id===id, cell=el('td');
      const marks=r.keep?sign(r.row.growth)+' '+sign(r.row.margin_change):r.group==='policy'?'×':'…';
      const b=el('button',marks,r.keep?(r.group==='both'?'build':'other'):'gap');
      const text=caption(r.id,r.year)+' · '+t.groups[r.group]+(r.keep?' · '+change(r.row):'');
      b.title=text;
      b.setAttribute('aria-label',text);
      b.setAttribute('aria-pressed',String(active));
      b.onclick=()=>{
        playback.pause();
        set({id:firm,year:r.year});
        $('cases').querySelector('[aria-pressed=true]').focus({preventScroll:true});
      };
      if(active)$('chosen').textContent=text;
      cell.append(b);
      row.append(cell);
    }
    body.append(row);
  }
  const aside=$('compare');
  aside.replaceChildren(el('h3',t.summary));
  for(const [label,group] of [[t.bothLong,data.build],[t.context,data.others]]) {
    const count=el('div',label,'stat');
    count.append(el('b',t.counts(group.both,group.count)));
    aside.append(count);
  }
  const table=el('table');
  table.setAttribute('aria-label',t.bothLong+' / '+t.context);
  const outcomes=tableHead(table,t.outcomes.slice(0,3));
  ['sold','held','both','fell','joint'].forEach((key,i)=>{
    const row=el('tr'), label=el('th',t.outcomes[i+3]);
    label.scope='row';
    row.append(label);
    for(const g of [data.build,data.others])row.append(el('td',g[key]+' / '+g.count));
    outcomes.append(row);
  });
  aside.append(table);
  if(basis==='all')aside.append(el('p',t.insight));
  else aside.append(el('p',t.averageNote));
  aside.append(el('p',t.allNote));
}

function bridge() {
  const {previous:p,row:r}=windowFor('electron',2022);
  const values=[p.days,r.days,r.prior_basis_days],max=Math.max(...values);
  $('bridge').replaceChildren(...values.map((v,i)=>{
    const row=el('div'),track=el('span'),bar=el('i');
    bar.style.width=v/max*100+'%';
    track.append(bar);
    row.append(el('span',t.bridge[i]),track,el('b',fmt(v)+' '+t.days));
    return row;
  }));
  $('notes').replaceChildren(link(t.tel,r.url+'#page='+r.note.page),
    link(t.adv,windowFor('advantest',2019).row.url+'#page=64'));
}

function reports() {
  const id=state.id,firm=inventory[id];
  $('records').value=id;
  $('mix').textContent=t.mix[id];
  $('units').textContent=name(id)+' · '+firm.ticker+' · '+t.unit[firm.unit];
  const labels=[t.close,t.posted,t.revenue,t.cost,t.gross,t.stock,t.gm,t.income,t.balance];
  const body=tableHead($('statements'),labels);
  $('extra').hidden=!(firm.rows[0].document||firm.rows[0].components);
  $('extra').open=false;
  $('documents').replaceChildren();
  for(const r of firm.rows) {
    const row=el('tr'),head=el('th',r.end);
    head.scope='row';
    row.append(head);
    if(r.reportYear===state.year)row.className='current';
    const page=key=>link(t.page(r[key]),original(r,key));
    const fields=[r.published,...['sales','cost','gross','stock'].map(k=>money(r[k],lang)),
      fmt(r.margin,2)+'%',page('incomePage'),page('inventoryPage')];
    fields.forEach((value,i)=>{
      const cell=el('td');
      cell.dataset.label=labels[i+1];
      cell.append(value);
      row.append(cell);
    });
    body.append(row);
    if(r.document||r.components) {
      const items=r.document?[r.document]:
        ['finished','work','materials'].map((k,i)=>t.componentLabels[i]+' '+money(r.components[k],lang));
      $('documents').append(el('p',r.reportYear+' · '+items.join(' · ')));
    }
  }
  const links=$('issuer');
  links.replaceChildren(link(t.history,caseLink(id,lang,state.year)));
  if(firm.market==='HK')links.append(link(t.lookup,reportsLink(id,lang)));
  if(id==='xiaomi')links.append(link(t.p16,windowFor('xiaomi',2024).row.url+'#page=16'));
}

function set(patch) {
  const companyChanged=patch.id&&state.id!==patch.id;
  if(patch.year)sourceYear=null;
  Object.assign(state,patch);
  if(patch.id||patch.metric||Object.keys(patch).length===0) {
    drawPlot($('comparison'),state,lang,(next,focus)=>{
      playback.pause();
      set(next);
      $('comparison').querySelector(focus).focus({preventScroll:true});
    });
  }
  const url=new URL(location.href);
  sync(url.searchParams,state);
  if(sourceYear)url.searchParams.set('paper',sourceYear);
  else url.searchParams.delete('paper');
  if(url.href!==location.href)history.replaceState(null,'',url);
  $('scrub').value=state.year;
  $('year').textContent=t.base(state.year);
  $('comparison').querySelectorAll('.stock-bars button').forEach((b,i)=>{
    b.setAttribute('aria-pressed',String(years[i]===state.year));
  });
  explain();
  grid();
  $('timingFirm').value=state.id;
  drawTiming($('intervals'),$('timingDetail'),state.id,sourceYear??state.year,lang,t,year=>{
    playback.pause();
    sourceYear=endpoint(String(year));
    set(sourceYear?{}:{year});
    $('intervals').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  });
  if(companyChanged||Object.keys(patch).length===0) {
    const [title,text]=t.examples[state.id]??[t.chart,t.premise];
    $('chart').textContent=title;
    $('premise').textContent=text;
    reports();
  }
  $('statements').querySelectorAll('tbody tr').forEach((row,i)=>{
    row.classList.toggle('current',inventory[state.id].rows[i].reportYear===state.year);
  });
  $('issuer').firstElementChild.href=caseLink(state.id,lang,state.year);
  $('inside').href='inventory-mix.html?company='+state.id+'&year='+state.year+'#'+lang;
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
  for(const id of ['rubric','title','answer','chart','premise','explain','matrix','gridLegend','symbols','read',
                    'note21','policyTitle','bridgeText','estimate','note','why','originals','guide','detail',
                    'reading','limit','timingTitle','timingIntro','timingScale','timingBound','timingLimit'])$(id).textContent=t[id];
  $('scrub').setAttribute('aria-label',t.slider);
  $('scrub').oninput=e=>playback.seek(+e.target.value);
  $('play').onclick=playback.toggle;
  $('read').onclick=()=>{
    playback.pause();
    $('comparison').focus({preventScroll:true});
    $('comparison').scrollIntoView({block:'start'});
  };
  for(const selector of [$('records'),$('timingFirm')]){
    selector.setAttribute('aria-label',t.select+' · '+(selector.id==='records'?t.originals:t.timingTitle));
    selector.replaceChildren(...firms.map(id=>new Option(name(id),id)));
    selector.onchange=e=>{playback.pause();set({id:e.target.value})};
  }
  $('timingMethods').replaceChildren(related('inventoryResultsMethods'));
  $('inside').textContent=topic('mix',lang).name+' →';
  $('methods').replaceChildren(related('mixMethods'),related('inventoryMethods'),
    link(t.more,'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=295247'));
  document.querySelector('.pages').replaceChildren(...['cashCases','spending','investing','overview'].map(related));
  bridge();
  set({});
}
window.addEventListener('hashchange',render);
for(const e of ['pagehide','beforeprint'])window.addEventListener(e,playback.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)playback.pause()});
render();
