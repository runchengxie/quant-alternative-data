import {topic} from './library.mjs';
import {player} from './playback.mjs';
import {choices,el} from './growth-plot.mjs';
import {table} from './research-table.mjs';
import {format} from './rank-model.mjs';
import {view,years,rules,yearData,changeCount,contrasts,errors,means,interval} from './rd-selection-model.mjs';
import {mount} from './rd-selection-chart.mjs';
import {copy} from './rd-selection-copy.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const state=view(new URLSearchParams(location.search));
let lang,t,fmt,figure,group=0;
const range=d=>fmt.range(d.rerank_low,d.rerank_high);
const timer=player({
  frames:()=>years,current:()=>state.year,show:y=>figure.seek(y),
  status:active=>{
    write('play',active?t.pause:t.play);
    $('play').setAttribute('aria-pressed',String(active));
  }
});

function forecasts(){
  const {number,count,signed}=fmt;
  const key=errors(state.rule)[group];
  const next=years.map(year=>yearData({...state,year}).panel.accuracy[key]);
  table('accuracy',t.errors,next.map((d,i)=>[
    years[i],count(d.formed),count(d.observed),number(d.base),number(d.error),signed(d.gain)
  ]));
  const index=years.indexOf(state.year),current=next[index];
  $('accuracy').tBodies[0].rows[index].classList.add('current');
  write('missing',t.missing(state.year,interval(fmt,current.error_low,current.error_high),
    current.formed===current.observed));
  [...$('cohorts').querySelectorAll('button')].forEach((button,i)=>button.setAttribute('aria-pressed',String(i===group)));
}

function change({panel,m,d,slots}){
  const {rule,year}=state,{status,support,accuracy}=panel;
  const {count,number}=fmt;
  const avg=means(rule);
  $('seek').value=years.indexOf(year);
  $('seek').setAttribute('aria-valuetext',t.next(year));
  write('year',t.next(year));
  write('rule',t.notes[rules.indexOf(rule)]);
  write('counts',t.counts(...[accuracy.all.formed,accuracy.read.formed,support.used_groups,support.used_firms].map(count)));
  write('total',t.total(...[accuracy[rule].formed,accuracy.all.observed,accuracy.all.formed].map(count)));
  $('screen').href='rd-screen.html?year='+year+'&rule='+(rule==='both'?'extended':'hit')+'#'+lang;
  write('period',t.next(year)+' · '+t.terms[rules.indexOf(rule)]);
  function compare(id,rows,aggregate){
    table(id,t.columns,contrasts.map((k,i)=>[t.pairs[i],
      aggregate?number(rows[k].changed,2)+'%':count(changeCount(rows[k]))+' / '+count(slots), range(rows[k])]));
  }
  compare('differences',m,false);
  compare('summary',avg,true);
  write('reading',t.reading(year,count(changeCount(m.matched_free)),count(changeCount(m.screen_matched))));
  write('signal',t.signal(number(avg.gain.all),number(avg.gain[rule])));
  const unknown=Math.round(slots*(d.missing_in+d.missing_out)/100);
  write('bounds',t.bounds(interval(fmt,d.pick_low,d.pick_high),unknown,range(d),
    count(accuracy.all.formed-accuracy.all.observed)));
  table('removed',t.skip,years.map(y=>{
    const summary=means(rule,y).screen_free;
    return [y,number(summary.changed,2)+'%',range(summary)];
  }));
  write('discards',t.breakdown(...[status.pilot,status.unmatched,status.late,status.unreadable,
    support.small_firms,support.short_firms,support.short_slots].map(count)));
  forecasts();
}

function render(){
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];fmt=format(lang);
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  timer.pause();
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['lead','title','protocol','aside','mix','explain','delta','note','gate','forecast','units',
    'sensitivity','omit','over','scope','caveat','follow'])write(key,t[key]);
  const initial=means('original').screen_free;
  write('answer',t.answer(fmt.number(initial.changed,1),fmt.number(-initial.rerank_high,2),fmt.number(-initial.rerank_low,2)));
  write('screen',t.link);
  $('seek').setAttribute('aria-label',t.years);
  $('seek').max=years.length-1;
  $('seek').oninput=e=>timer.seek(years[Number(e.target.value)]);
  $('play').onclick=timer.toggle;
  $('cohorts').replaceChildren(choices(t.errorKeys.map((v,i)=>[i,v]),group,t.forecast,i=>{
    timer.pause();group=i;forecasts();
  }));
  figure=mount($('comparison'),state,lang,false,change);
  $('comparison').onclick=()=>timer.pause();
  $('methods').href=topic('selectionMethods',lang).href;
  write('methods',t.methods+' ↗');
  $('follow').href=topic('sales',lang).href;
  document.querySelector('.pages').replaceChildren(...['rdScreen','profitRanks','gross','korea','coverage','overview'].map(k=>{
    const item=topic(k,lang);
    return Object.assign(el('a',item.name),{href:item.href});
  }));
}

window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
