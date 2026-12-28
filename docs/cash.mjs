import {player} from './playback.mjs';
import {topic} from './library.mjs';
import {articleLink} from './reading-model.mjs';
import {caseLink,inventoryLink,manufacturers} from './rd-companies.mjs';
import {annual,dates,cashLink,formatAmount,issuers,names,issuerName,pageList,signedTotal,sourceUrl,staircase,state} from './cash-model.mjs';
import {text} from './cash-copy.mjs';

const $=id=>document.getElementById(id);
const el=(tag,value='',style='')=>{
  const element=document.createElement(tag);
  element.textContent=value;
  if(style)element.className=style;
  return element;
};
const link=(caption,url)=>{
  const a=el('a',caption);
  a.href=url;
  return a;
};
let lang,t;
const view=state(new URLSearchParams(location.search));
const fmtDate=s=>new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',{dateStyle:'medium',timeZone:'UTC'}).format(new Date(s));
const role=b=>b.total?'total':b.value>=0?'plus':'minus';
const options=()=>dates(view.id,view.changes);
const playback=player({
  frames:options,current:()=>view.year,
  show:year=>{view.year=year;refresh(true)},
  status:running=>{
    $('observation').setAttribute('aria-live',running?'off':'polite');
    $('play').textContent=running?t.pause:t.play;
    $('play').setAttribute('aria-pressed',String(running));
  }
});

function draw(row,labels,values) {
  const {bars,zero}=staircase(values);
  const graph=$('waterfall');
  graph.style.setProperty('--zero',zero+'%');
  graph.replaceChildren(...bars.map((b,i)=>{
    const line=el('div','','step '+role(b));
    const plot=el('span','','plot');
    plot.setAttribute('aria-hidden','true');
    plot.style.setProperty('--end',b.endAt+'%');
    plot.style.setProperty('--left',b.left+'%');
    plot.style.setProperty('--span',(b.right-b.left)+'%');
    if(b.value)plot.append(el('i'));
    line.append(el('span',labels[i]),plot,el('b',formatAmount(b.value,row.unit,lang,false,view.changes||!b.total)));
    return line;
  }));
  $('asof').textContent=t.at(fmtDate(row.end))+' · '+t.units[row.unit];
  $('explain').textContent=(view.changes?t.compare:t.how)+' '+t.round;
}

function evidence(row,prior,labels) {
  const docs=prior?[prior,row]:[row];
  const headers=[t.item,...docs.map(d=>d.end.slice(0,4))];
  if(prior)headers.push(t.yearDiff);
  const tr=el('tr');
  for(const value of headers){
    const th=el('th',value);
    th.scope='col';
    tr.append(th);
  }
  $('columns').replaceChildren(tr);
  $('table-unit').textContent=t.printed[row.unit];
  $('ledger').replaceChildren(...labels.map((caption,i)=>{
    const r=el('tr'),name=el('th',caption);
    name.scope='row';
    r.append(name);
    const amounts=docs.map(d=>d.amounts[i]);
    if(prior)amounts.push(row.change[i]);
    amounts.forEach((v,j)=>{
      const cell=el('td',formatAmount(v,row.unit,lang,true,j===2));
      cell.dataset.label=headers[j+1];
      r.append(cell);
    });
    return r;
  }));
  $('filings').replaceChildren(...docs.reverse().map(d=>{
    const refs=el('div');
    refs.append(el('span',d.end.slice(0,4)+' · '+t.filed+' '+fmtDate(d.published)));
    for(const p of pageList(d))refs.append(link(d.id==='txn'?t.report(p):t.page(p),sourceUrl(d,p)));
    return refs;
  }));
}

function context(row) {
  const {id,year}=view;
  const slot=$('context');
  slot.replaceChildren();
  if(id==='tagen'&&year===2022)slot.append(link(t.tax,sourceUrl(annual(id,2023),121)));
  if(id==='tagen'&&year===2024)slot.append(link(t.caseLink,articleLink('000090',lang)));
  const p=({'tagen2023':28,'tagen2025':24,'nintendo2025':19})[id+year];
  if(p)slot.append(link(t.before+' · '+t.page(p),sourceUrl(row,p)));
  if(manufacturers.includes(id))slot.append(link(topic('inventory',lang).name+' →',inventoryLink(id,lang,year)));
  if(id==='lenovo'||id==='nintendo')slot.append(link(topic('spending',lang).name+' →',caseLink(id,lang,year)));
}

function following(row) {
  const next=annual(row.id,view.year+1);
  $('check-next').open=false;
  $('future').textContent=t.future;
  const outcome=$('outcome');
  if(!next){outcome.replaceChildren(el('p',t.noNext));return}
  const value=r=>formatAmount(r.amounts[5],r.unit,lang);
  outcome.replaceChildren(el('p',t.next(value(row),value(next),t.units[row.unit])+' '+t.later),
    link(t.seeNext(view.year+1),cashLink(row.id,view.year+1,lang)));
}

function refresh(sync=false) {
  const {id,year,changes}=view;
  const row=annual(id,year),prior=annual(id,year-1);
  if(sync)history.replaceState(history.state,'',cashLink(id,year,lang,changes));
  const name=issuerName(id,lang);
  document.title=name+' '+year+' · '+t.title+' · Filing Atlas';
  $('answer').textContent=t.leads[id];
  for(const b of $('firms').children)b.setAttribute('aria-pressed',String(b.value===id));
  for(const b of $('ticks').children){
    b.hidden=changes&&+b.value===dates(id)[0];
    b.setAttribute('aria-pressed',String(+b.value===year));
  }
  $('chart').textContent=t.plot(name,changes);
  $('scrub').min=options()[0];
  $('scrub').value=year;
  $('scrub').setAttribute('aria-valuetext',fmtDate(row.end));
  $('annual').setAttribute('aria-pressed',String(!changes));
  $('change').disabled=!prior;
  $('change').setAttribute('aria-pressed',String(changes));
  const labels=[t.basis[row.basis],...t.labels];
  const values=changes?row.change:row.amounts;
  draw(row,labels,values);
  $('combined').textContent=changes?t.shift:t.sum;
  $('unit').textContent=t.units[row.unit];
  $('sum').textContent=formatAmount(signedTotal(values),row.unit,lang,false,true);
  $('why').textContent=t.notes[id][year-2020];
  $('scope').textContent='¹ '+t.scopes[id];
  context(row);
  evidence(row,prior,labels);
  following(row);
}

function render(){
  lang=location.hash==='#zh'?'zh':'en';
  t=text[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  playback.pause();
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['title','rubric','logic','use','exact','limit'])$(key).textContent=t[key];
  $('residual').textContent='² '+t.residual;
  $('firms').setAttribute('aria-label',t.companies);
  $('firms').replaceChildren(...names.map(id=>{
    const b=el('button',issuerName(id,lang));
    b.value=id;
    b.append(el('span',issuers[id][0]));
    b.onclick=()=>{playback.pause();view.id=id;refresh(true)};
    return b;
  }));
  $('view').setAttribute('aria-label',t.mode);
  ['annual','change'].forEach((id,i)=>{
    $(id).textContent=t.modes[i];
    $(id).onclick=()=>{playback.pause();view.changes=i===1;refresh(true)};
  });
  $('scrub').setAttribute('aria-label',t.year);
  $('scrub').oninput=e=>playback.seek(Math.max(+e.target.value,options()[0]));
  $('ticks').replaceChildren(...dates(view.id).map(y=>{
    const b=el('button',y);
    b.value=y;
    b.onclick=()=>playback.seek(y);
    return b;
  }));
  $('play').onclick=playback.toggle;
  $('legend').replaceChildren(...t.legend.map((word,i)=>{
    const item=el('b',word,['total','plus','minus'][i]);
    item.prepend(el('i'));
    return item;
  }));
  const related=k=>{const r=topic(k,lang);return link(r.name+(r.external?' ↗':''),r.href)};
  $('research').replaceChildren(related('cashForecast'),related('cashMethods'),link(t.paper,
    'https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows'));
  document.querySelector('.pages').replaceChildren(...['cash','investing','spending','overview'].map(related));
  refresh();
}
for(const event of ['pagehide','beforeprint'])window.addEventListener(event,playback.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)playback.pause()});
for(const key of ['check-next','numbers'])$(key).addEventListener('toggle',()=>{if($(key).open)playback.pause()});
window.addEventListener('hashchange',render);
render();
