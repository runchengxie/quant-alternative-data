import {topic} from './library.mjs';
import {format,markets,researchLink,salesLink} from './growth-model.mjs';
import {el,choices} from './growth-plot.mjs';
import {caseLink} from './rd-companies.mjs';
import {copy} from './sales-copy.mjs';
import {bases,chartScale,forecastRows,modelComparison,readings,records,salesState,select} from './sales-model.mjs';

const $=id=>document.getElementById(id);
const scale=chartScale(),state=salesState(new URLSearchParams(location.search));
let t,lang,fmt,points;

function selectControl(id,key,keys) {
  $(id).replaceChildren(choices(keys.map(k=>[k,t[k]]),state[key],t[key],value=>{
    state[key]=value;
    update();
    $(id).querySelector('[aria-pressed=true]').focus({preventScroll:true});
  }));
}

function joint(values) {
  const bar=el('span',undefined,'connector');
  bar.setAttribute('aria-hidden','true');
  const [a,b]=values.map(scale.left);
  // A narrow screen can put both markers inside the same pixel cluster. Preserve
  // the horizontal scale and stagger only the vertical positions of nearby points.
  const offset=a!=null&&b!=null&&Math.abs(a-b)<15?17:0;
  if(a!=null&&b!=null) {
    const ns='http://www.w3.org/2000/svg';
    const svg=document.createElementNS(ns,'svg'),line=document.createElementNS(ns,'line');
    line.setAttribute('x1',a+'%');
    line.setAttribute('x2',b+'%');
    line.setAttribute('y1',(50-offset)+'%');
    line.setAttribute('y2',(50+offset)+'%');
    svg.append(line);
    bar.append(svg);
  }
  for(const [i,x] of [a,b].entries()) {
    if(x==null) continue;
    const mark=el('i',undefined,i===0?'before':'after');
    mark.style.left=x+'%';
    mark.style.top=(i===0?50-offset:50+offset)+'%';
    bar.append(mark);
  }
  return bar;
}
function plot(active) {
  const {market,basis,year}=state;
  const all=records(market);
  const axis=el('div',undefined,'axis');
  axis.setAttribute('aria-hidden','true');
  const tick=new Intl.NumberFormat(lang,{signDisplay:'exceptZero',maximumFractionDigits:1});
  for(const n of [-scale.max,0,scale.max]) axis.append(el('span',tick.format(n).replace('-', '−')));
  $('key').replaceChildren(el('span',t.before,'before'),el('span',t.after,'after'));
  const go=index=>{
    if(!all[index]) return;
    state.year=all[index].year;
    update();
    $('lines').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  };
  const rows=all.map((r,i)=>{
    const values=readings(r,basis);
    const b=el('button',undefined,'link-row');
    b.type='button';
    b.setAttribute('aria-pressed',String(year===r.year));
    b.setAttribute('aria-label',[t.period(r.year),t.before+' '+fmt.rank(values[0]),
      t.after+' '+fmt.rank(values[1])].join(', '));
    b.append(el('span',r.year??t.mean),joint(values),el('b',fmt.rank(values[0]),'was'),
      el('b',fmt.rank(values[1]),'now'));
    b.onclick=()=>go(i);
    b.onkeydown=e=>{
      const j={ArrowUp:i-1,ArrowDown:i+1,Home:0,End:all.length-1}[e.key];
      if(j!==undefined) {e.preventDefault();go(j)}
    };
    return b;
  });
  $('lines').replaceChildren(axis,...rows);
  $('read').replaceChildren(el('h3',t[market]+' · '+t.period(year)),
    el('p',t.count(fmt.count(active.n))),el('strong',t.desc(...readings(active,basis).map(fmt.rank))),
    el('p',t.context[basis]),el('p',t.reading),el('p',t.path(fmt.rank(active.history))));
}

function forecasts() {
  const {market,basis,year}=state;
  const rows=forecastRows(market), last=rows.at(-1);
  const selected=rows.find(r=>r.year===year)??last;
  const table=el('table');
  table.createCaption().textContent=t.caption;
  const header=table.createTHead().insertRow();
  for(const label of t.column) {
    const cell=el('th',label);
    cell.scope='col';
    header.append(cell);
  }
  const body=table.createTBody();
  for(const r of rows) {
    const tr=body.insertRow(),head=el('th',r.year??t.mean);
    head.scope='row';
    tr.append(head);
    if(r===selected) tr.className='picked';
    for(const v of modelComparison(r,basis).errors) tr.insertCell().textContent=points(v);
  }
  $('forecast').replaceChildren(table);
  const {currentGain,historyGain}=modelComparison(selected,basis);
  const title=el('h3',t.gainTitle+' · '+(selected.year??t.mean));
  const detail=$('gain');
  detail.replaceChildren(title);
  for(const [label,v] of [[t.currentLabel,currentGain],[t.addedLabel,historyGain]]) {
    const description=el('div',label);
    const signed=v>0?t.better:v<0?t.worse:t.same;
    description.append(el('b',v==null?'—':v===0?signed:t.magnitude(signed,points(Math.abs(v)))));
    detail.append(description);
  }
  const trained=selected.year?t.training(selected.year,selected.train_end,fmt.count(selected.train_n),
    fmt.count(selected.n)):t.testWindow;
  const wins=rows.slice(0,-1).filter(r=>modelComparison(r,basis).historyGain>0).length;
  detail.append(el('p',trained),el('p',t.wins(wins)));
}

function membership(r) {
  $('cohort').textContent=t[state.market]+' · '+(state.year??t.whole);
  $('common').replaceChildren(...['high','low'].map(key=>{
    const count=r[key+'_overlap'];
    const group=el('div',undefined,'fraction'),track=el('span'),mark=el('i');
    const share=r.size&&Number.isInteger(count)?count/r.size:null;
    if(share!=null) {
      mark.style.width=(100*share)+'%';
      track.append(mark);
    }
    group.append(el('div',t[key]),track,el('b',fmt.rate(share)),
      el('small',t.joined(fmt.count(count),fmt.count(r.size))));
    return group;
  }));
  $('other').replaceChildren(el('h3',t.fixed),el('p',t.aligned(fmt.rank(r.alignment),fmt.rank(r.adjusted))),
    el('p',t.matched));
}

function update() {
  history.replaceState(null,'',salesLink(state,lang));
  for(const id of ['market','forecast-market']) selectControl(id,'market',markets);
  for(const id of ['basis','models']) selectControl(id,'basis',bases);
  const active=select(state.market,state.year);
  plot(active);
  forecasts();
  membership(active);
  $('comparison').href=researchLink({...state,stage:state.basis==='own'?'own':'current'},lang);
}

function render() {
  lang=location.hash==='#zh'?'zh':'en';
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  t=copy[lang];
  fmt=format(lang);
  const formatter=new Intl.NumberFormat(lang==='zh'?'zh-CN':'en-US',{minimumFractionDigits:3,maximumFractionDigits:4});
  points=v=>Number.isFinite(v)?formatter.format(v):'—';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['rubric','title','answer','test','question','guide','mechanism','comparison','example',
    'predict','process','rounding','evaluation','overlap','construction','units','screen','pricing','limits'])
    $(key).textContent=t[key];
  if(t.titleParts) $('title').replaceChildren(...t.titleParts.map(s=>el('span',s)));
  $('example').href=caseLink('lenovo',lang,2024);
  const cn=select('CN',null);
  $('price').textContent=t.price(fmt.count(cn.formed),...[cn.ps_current,cn.ps_controlled,cn.ps_history].map(fmt.rank));
  const link=(name,href)=>{
    const a=el('a',name);
    a.href=href;
    return a;
  };
  const related=k=>{
    const item=topic(k,lang);
    return link(item.name+(item.external?' ↗':''),item.href);
  };
  $('sources').replaceChildren(related('salesMethods'),link(t.paper,'https://doi.org/10.2307/2983064'),
    link(t.inspiration,'https://www.sparklinecapital.com/post/international-intangible-value'));
  document.querySelector('.pages').replaceChildren(...['investing','spending','cash','overview'].map(related));
  update();
}
window.addEventListener('hashchange',render);
render();
