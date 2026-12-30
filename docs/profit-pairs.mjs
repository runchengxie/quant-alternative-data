import {player} from './playback.mjs';
import {topic} from './library.mjs';
import {el} from './growth-plot.mjs';
import {table} from './research-table.mjs';
import {link as lossLink} from './spread-model.mjs';
import {copy as lossCopy} from './spread-copy.mjs';
import {evidence} from './pair-data.mjs';
import {copy} from './pair-copy.mjs';
import {draw} from './pair-chart.mjs';
import {filingEvidence} from './us-verification.mjs';
import {view,sync,result,years,rules,markets,scenario,balance,format,cashBands} from './pair-model.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const state=view(new URLSearchParams(location.search));
let t,fmt,lang;
const timer=player({
  frames:()=>years,current:()=>state.year,
  show:year=>{state.year=year;remember();show()},
  status:running=>{write('play',running?t.pause:t.play);$('play').setAttribute('aria-pressed',String(running))}
});

function remember() {
  const url=new URL(location.href);
  sync(url.searchParams,state);
  history.replaceState(null,'',url);
}
function assumption(r){
  const share=state.share;
  $('assume').disabled=!r.missing;
  $('assume').value=share;
  $('assume').setAttribute('aria-valuetext',fmt.rate(share));
  write('assumed',r.missing?fmt.rate(share):'—');
  write('impact',t.estimate(fmt.rate(scenario(r,share))));
  const point=balance(r);
  write('threshold',!r.missing?t.flat:point!==null?t.cross(fmt.rate(point)):
    r.low>50?t.safe(fmt.rate(r.low)):t.weak);
}
function tables(){
  const m=state.market,{industry,year,industries}=evidence[m];
  const {count,range,rate}=fmt;
  write('yearly',t.yearly(t[m]));
  table('record',t.annual,[...years,null].map(y=>{
    const r=result(m,y);
    return [y??t.all,...[r.total,r.wins,r.losses,r.ties,r.missing].map(count),rate(r.rate),range(r.low,r.high)];
  }));
  const bands=cashBands(m);
  write('bands',t.bands(t[m]));
  write('grouped',t.grouped);
  write('split',t.split(t[m],...bands.map(r=>rate(r.rate)))+' '+t.bandNote[m]);
  table('gaps',t.bandLabels,bands.map((r,i)=>[
    t.leads[i],count(r.known)+' / '+count(r.total),rate(r.rate),range(r.low,r.high)
  ]));
  write('check',t.check(t[m]));
  table('checks',t.labels,rules.map((rule,i)=>{
    const r=result(m,null,rule);
    return [t.names[i],count(r.known)+' / '+count(r.total),rate(r.rate),range(r.low,r.high),r.above+' / '+years.length];
  }));
  const limits=x=>range(x.min[1],x.max[1]);
  write('omit',t.omit(count(industries),limits(year),limits(industry)));
}
function show(){
  const {year,market}=state;
  const r=result(market,year);
  write('loss-follow',lossCopy[lang].read);
  $('loss-follow').href=lossLink({market,year},lang);
  const index=year===null?0:years.indexOf(year)+1;
  draw($('chart'),state,lang,timer.seek,m=>{
    timer.pause();
    state.market=m;
    remember();
    tables();
    show();
  });
  write('year',year??t.all);
  $('seek').value=index;
  $('seek').setAttribute('aria-valuetext',t.period(year));
  write('focus',t[market]+' · '+(year?t.label(year):t.all));
  write('formation',t.formation(...[r.eligible,r.pairs,r.unpaired,r.total].map(fmt.count)));
  write('status',t.status(...[r.total,r.known,r.wins,r.losses,r.ties].map(fmt.count)));
  write('cases',t.cases(...[r.missing,r.cashAbsent,r.peerAbsent,r.both].map(fmt.count)));
  assumption(r);
  filingEvidence(state,lang,timer.seek,()=>{
    timer.pause();
    state.market='US';
    remember();
    tables();
    show();
    $('us-title').focus({preventScroll:true});
    $('us-title').scrollIntoView({block:'start',behavior:'instant'});
  });
  for(const [i,row] of Array.from($('record').tBodies[0].rows).entries()){
    row.classList.toggle('current',i===(year===null?years.length:index-1));
  }
}
function render(){
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  fmt=format(lang);
  timer.pause();
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['title','rubric','start','match','example','missing','assumption','caution',
    'how','changes','explain','findings','limits','methods'])write(key,t[key]);
  write('answer',t.answer(...markets.map(m=>fmt.rate(result(m,null).rate))));
  $('seek').setAttribute('aria-label',t.seek);
  $('seek').oninput=e=>timer.seek(years[+e.target.value-1]??null);
  $('play').onclick=timer.toggle;
  $('assume').oninput=e=>{
    timer.pause();
    state.share=+e.target.value;
    remember();
    assumption(result(state.market,state.year));
  };
  tables();
  show();
  $('methods').href=topic('profitPairMethods',lang).href;
  document.querySelector('.pages').replaceChildren(...['profitRanks','cashForecast','korea','selection','overview'].map(id=>{
    const item=topic(id,lang);
    return Object.assign(el('a',item.name),{href:item.href});
  }));
}
window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
