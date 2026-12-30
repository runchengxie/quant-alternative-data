import {topic} from './library.mjs';
import {choices,el} from './growth-plot.mjs';
import {player} from './playback.mjs';
import {table} from './research-table.mjs';
import {copy} from './rd-screen-copy.mjs';
import {coverage} from './rd-screen-data.mjs';
import {review} from './rd-pages-data.mjs';
import {years,rules,markets,boards,counts,panel,annual,recent,view,sync,chartRow} from './rd-screen-model.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const displayYears=[...years].reverse();
const state=view(new URLSearchParams(location.search));
let lang,t,number,percent;
const num=value=>number.format(value);
const share=value=>value===null?'—':percent.format(value);
const fraction=r=>r.read?t.tally(num(r.found),num(r.read)):t.none;

function update(){
  const {year,rule}=state;
  const idx=years.indexOf(year);
  $('seek').value=idx;
  $('seek').setAttribute('aria-valuetext',String(year));
  write('year',year);
  write('period',t.period(year));
  write('rule',t.notes[rule]);
  write('change',t.change(...markets.map(market=>{
    const r=annual(market,year);
    return r?num(r.extended-r.hit):'—';
  })));
  $('change').hidden=chartRow(year,rule).some(r=>!r.read);
  $('tally').replaceChildren(...chartRow(year,rule).flatMap((r,i)=>[
    el('dt',t.labels[i]),el('dd',fraction(r))
  ]));
  [...$('bars').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(displayYears[i]===year)));
}

function save(){
  const url=new URL(location.href);
  sync(url.searchParams,state);
  history.replaceState(null,'',url);
}

const timer=player({
  frames:()=>years,current:()=>state.year,show:year=>{state.year=year;save();update()},
  status:active=>{
    write('play',active?t.pause:t.play);
    $('play').setAttribute('aria-pressed',String(active));
  }
});

function draw(){
  $('bars').setAttribute('aria-label',t.terms[state.rule]);
  $('bars').replaceChildren(...displayYears.map(year=>{
    const row=chartRow(year,state.rule);
    const b=el('button'),track=el('span',undefined,'track');
    b.type='button';
    b.append(el('strong',year),track);
    b.setAttribute('aria-label',[year,...row.map((r,i)=>t.labels[i]+' '+fraction(r))].join(' · '));
    for(const r of row){
      const bar=el('i');
      bar.style.width=(r.share??0)*100+'%';
      if(!r.share)bar.className='empty';
      track.append(bar);
      b.append(el('span',share(r.share),'value'));
    }
    b.onclick=()=>timer.seek(year);
    return b;
  }));
  update();
}

function agreement(){
  // Always compare the original rule, independently of the slider above.
  const {selected,other}=review.outcomes;
  write('second',t.second(...coverage.draw.map(num),num(selected.same)));
  table('witness',t.matrix,[selected,other].map(({reports,witness},i)=>
    [t.screened[i],num(reports),num(witness),num(reports-witness)]));
  write('meaning',t.meaning(num(other.uncertain),num(selected.reports-selected.witness),num(other.witness)));
  table('breakdown',t.splitColumns,markets.flatMap((m,i)=>
    ['recent-1','recent-0','early-0'].map(type=>{
      const [n,k]=review.strata[m+'-'+type];
      return [t.labels[i]+' · '+(type==='early-0'?'2015–20':'2021–25'),t.screened[type.endsWith('1')?0:1],num(n),num(k)];
    })));
  const [n,k,,both]=review.strata['SH-recent-0'];
  write('recent',t.recent(num(n),num(k),num(both)));
  const {documents,pages,expense,original,other:extra,thin}=review.ocr;
  write('image',t.image(...[documents,Object.values(pages).reduce((a,b)=>a+b,0),pages.ok,thin,expense,original,extra].map(num)));
}

function totals(){
  const [sz,sh]=markets.map(recent);
  const part=r=>t.summary(num(r.hit),num(r.read));
  write('answer',t.answer(part(sz),part(sh),share(sz.hit/(sz.hit+sh.hit))));
  table('paths',t.columns,boards.map((code,i)=>[t.names[i],...coverage.boards[code].map(num)]));
  const {cells,SZ,SH}=coverage.paired;
  write('match',t.match(num(cells),share(SZ[1]),share(SH[1]),share(SZ[2]),share(SH[2])));
  write('caveat',t.caveat(num(SZ[0]),num(SH[0])));
  const {codes,start,end}=panel('SZ','change');
  write('held',t.held(num(codes),num(start),num(end)));
  table('constant',t.tab,markets.flatMap((market,i)=>[false,true].map(strict=>{
    const p=panel(market,'change',strict);
    return [strict?t.strict:t.labels[i],num(p.codes),num(p.start),num(p.end)];
  })));
  const five=panel('SZ','five'),pilot=counts(coverage.pilot);
  write('sample',t.sample(num(pilot.hit),num(pilot.read),num(five.codes),num(five.always)));
  agreement();
  write('source',t.source(num(coverage.archive[0]+6),num(coverage.expansion[1]),num(coverage.otherYears),
                         num(coverage.failures[0]),num(coverage.failures[1])));
  table('rows',[t.first,...t.columns.slice(1)],markets.flatMap((market,i)=>coverage.annual[market]
    .map(([year,...values])=>[t.labels[i]+' '+year,...values.map(num)])));
}

function render(){
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  const locale=lang==='zh'?'zh-CN':'en-US';
  number=new Intl.NumberFormat(locale);
  percent=new Intl.NumberFormat(locale,{style:'percent',maximumFractionDigits:1});
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  timer.pause();
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const id of ['rubric','title','chart','read','find','example','boards','scope','fixed','reg','pilot',
    'check','pairs','parts','missed','lesson','boundary','byYear'])write(id,t[id]);
  if(t.titleParts)$('title').replaceChildren(...t.titleParts.map(v=>el('span',v)));
  $('rules').replaceChildren(choices(rules.map(rule=>[rule,t.terms[rule]]),state.rule,t.scopeLabel,rule=>{
    timer.pause();
    state.rule=rule;
    save();
    [...$('rules').querySelectorAll('button')].forEach((b,i)=>b.setAttribute('aria-pressed',String(rules[i]===rule)));
    draw();
  }));
  $('key').replaceChildren(...t.labels.map(label=>el('span',label)));
  $('axis').replaceChildren(...[0,.25,.5,.75,1].map(p=>el('span',share(p))));
  $('seek').max=years.length-1;
  $('seek').setAttribute('aria-label',t.seek);
  $('seek').oninput=e=>timer.seek(years[+e.target.value]);
  $('play').onclick=timer.toggle;
  draw();
  totals();
  $('detail-link').href=topic('screenMethods',lang).href;
  write('detail-link',t.detail+' ↗');
  $('investment').href=topic('rd',lang).href;
  write('investment',t.follow+' →');
  document.querySelector('.pages').replaceChildren(...['selection','profitRanks','gross','discussion','coverage','japan','overview'].map(key=>{
    const entry=topic(key,lang);
    return Object.assign(el('a',entry.name),{href:entry.href});
  }));
}

window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
