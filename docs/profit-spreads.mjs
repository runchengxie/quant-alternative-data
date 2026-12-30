import {player} from './playback.mjs';
import {topic} from './library.mjs';
import {el,choices} from './growth-plot.mjs';
import {table} from './research-table.mjs';
import {link as pairLink} from './pair-model.mjs';
import {draw} from './spread-chart.mjs';
import {copy} from './spread-copy.mjs';
import {years,markets,levels,cashFloors,series,switches,results,size,omissions,labels,sync,view}
  from './spread-model.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const state=view(new URLSearchParams(location.search));
let lang,t,fmt;

const timer=player({
  frames:()=>years,current:()=>state.year,
  show:y=>{state.year=y;show()},
  status:running=>{
    write('play',running?t.pause:t.play);
    $('play').setAttribute('aria-pressed',String(running));
  }
});

function select(id,items,value,label,change){
  const node=$(id);
  node.setAttribute('aria-label',label);
  node.replaceChildren(...items.map(([k,name])=>new Option(name,k??'',false,k===value)));
  node.onchange=()=>change(items[node.selectedIndex][0]);
}

function active(market){
  timer.pause();
  state.market=market;
  show();
}

function inspect(){
  const {market,year,all}=state,{count,plain,rate,signed,interval}=fmt;
  const r=switches(series(market,year),all);
  write('focus',t.focal(t[market],t.label(year)));
  write('basis',t.basis(all));
  write('direction',r.gap===0?t.equal:r.gap>0?t.less:t.more);
  write('change',t.net(r.gap,plain(r.gap)));
  write('status',t.count(...[r.total,r.known,r.missing,r.high,r.peer].map(count)));
  $('outcomes').replaceChildren(...['same','highOnly','peerOnly','neither'].flatMap((k,i)=>[
    el('dt',t[k]),el('dd',count([r.both,r.highOnly,r.peerOnly,r.neither][i]))
  ]));
  write('annual',t.annual(t[market]));
  $('caveat').hidden=market!=='US'||all;
  const yearsShown=[...years,null];
  table('record',t.years,yearsShown.map(y=>{
    const a=switches(series(market,y),all);
    return [t.label(y),count(a.known)+' / '+count(a.total),rate(a.cashRate),rate(a.peerRate),
      signed(a.gap),interval(a)];
  }));
  $('record').tBodies[0].rows[yearsShown.indexOf(year)].className='current';
  write('unseen',t.unseen(...[r.highConfirmed,r.highUnknown,r.peerConfirmed,r.peerUnknown].map(count)));
  write('bounds',r.missing?t.bound(signed(r.low),signed(r.highEnd)):t.exact(signed(r.gap)));
  $('outside').hidden=!(r.gap<r.low||r.gap>r.highEnd);
  write('pairs',t.switch);
  for(const id of ['pairs','back'])$(id).href=pairLink(market,year,lang);
}

function spread(){
  const {market,year}=state,{count,signed,interval}=fmt;
  const rows=series(market,year),r=results(rows);
  select('markets',markets.map(m=>[m,t[m]]),market,t.market,active);
  select('years',[null,...years].map(y=>[y,t.label(y)]),year,t.time,timer.seek);
  for(const id of ['base','scope'])write(id,t.focal(t[market],t.label(year)));
  write('lead',t.lead(count(r.ahead),count(r.behind),count(r.close),signed(r.gap),count(r.known)));
  const outcome=(n,x)=>[t.min(n),...[x.ahead,x.behind,x.close,x.missing].map(count),signed(x.gap),interval(x)];
  table('margins',t.threshold,levels.map(n=>outcome(n,results(rows,5,n))));
  table('floors',t.floor,cashFloors.map(n=>outcome(n,results(rows,n))));
  $('floors').tBodies[0].rows[1].className='current';
  const raw=size(rows);
  write('tail',t.tail(signed(raw.mean),signed(raw.median),signed(size(rows,5).mean),year));
  table('caps',t.sizeCols,[null,...levels].map(n=>{
    const a=size(rows,n);
    return [n===null?t.unlimited:t.min(n),signed(a.mean),a.low===null?t.unbounded:interval(a)];
  }));
  $('caps').tBodies[0].rows[2].className='current';
  const {issuer,year:exclude}=omissions(market);
  write('repeat',t.repeat(count(issuer.issuers),count(issuer.repeated)));
  const scope=(a,i)=>interval({low:a.min[i],highEnd:a.max[i]});
  table('checks',t.checks,t.metrics.map((k,i)=>[k,scope(issuer,i),scope(exclude,i)]));
}

function show(){
  const {year,all}=state;
  const url=new URL(location.href);
  sync(url.searchParams,state);
  history.replaceState(null,'',url);
  $('seek').value=year===null?0:years.indexOf(year)+1;
  $('seek').setAttribute('aria-valuetext',t.period(year));
  write('year',year??t.all);
  $('cohort').replaceChildren(choices([[false,t.both],[true,t.every]],all,t.choose,value=>{
    timer.pause();
    state.all=value;
    show();
    $('cohort').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  }));
  draw($('chart'),state,lang,timer.seek,active);
  inspect();
  spread();
}

function render(){
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  fmt=labels(lang);
  timer.pause();
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const k of ['title','rubric','answer','paired','note','window','caveat','range','outside','extreme','next',
    'full','question','calculation','screen','rule','headline','sizeIntro','exception','jump','remove','summary',
    'limit','methods','back'])write(k,t[k]);
  $('methods').href=topic('spreadMethods',lang).href;
  $('seek').setAttribute('aria-label',t.seek);
  $('seek').oninput=e=>timer.seek(years[+e.target.value-1]??null);
  $('play').onclick=timer.toggle;
  $('jump').onclick=()=>{
    state.market='CN';
    timer.seek(2024);
    $('headline').focus({preventScroll:true});
    $('headline').scrollIntoView({block:'start',behavior:'instant'});
  };
  document.querySelector('.pages').replaceChildren(...['profitPairs','profitRanks','cashForecast','korea','overview'].map(id=>{
    const item=topic(id,lang);
    return Object.assign(el('a',item.name),{href:item.href});
  }));
  show();
}
window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
