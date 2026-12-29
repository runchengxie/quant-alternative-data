import {player} from './playback.mjs';
import {topic} from './library.mjs';
import {el,choices} from './growth-plot.mjs';
import {table} from './research-table.mjs';
import {captions,draw,allocation,verdict} from './rank-cover.mjs';
import {view,sync,annual,average,format,influence,markets,matched,models,stress,summary,switched,timings,years} from './rank-model.mjs';
import {copy} from './rank-copy.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const params=new URLSearchParams(location.search);
const state=view(params);
let shift=/^(?:[1-4]?[0-9]|50)$/.test(params.get('shift'))?Number(params.get('shift')):0;
let lang,t,fmt;
const span=r=>fmt.range(r.rerank_low,r.rerank_high);
const period=r=>t[state.market]+' · '+t.label(r.year,r.n);
function remember() {
  const url=new URL(location.href);
  sync(url.searchParams,state);
  if(shift)url.searchParams.set('shift',shift);
  else url.searchParams.delete('shift');
  history.replaceState(null,'',url);
}

function condition(r) {
  const s=stress(r,shift);
  $('shift').disabled=s.mass===0;
  $('shift').value=shift;
  const values=t.scenario(50-shift,50+shift);
  $('shift').setAttribute('aria-valuetext',s.mass===0?t.immaterial:values);
  write('assumption',s.mass===0?'—':(50-shift)+' / '+(50+shift));
  write('impact',(s.mass>0?values+' ':'')+t.impact(fmt.signed(s.value)));
  write('tip',s.mass===0?t.immaterial:s.threshold!==null?t.threshold(fmt.number(s.threshold,2))
    :r.middle>0?t.stable:t.weak);
}

function select() {
  const r=summary(state),y=years(state),periods=[...y,null];
  const {number,count,range}=fmt;
  [...document.querySelectorAll('.rank-years button')].forEach((b,i)=>{
    b.setAttribute('aria-pressed',String(periods[i]===r.year));
  });
  $('seek').max=y.length;
  $('seek').value=periods.indexOf(r.year);
  $('seek').setAttribute('aria-valuetext',period(r));
  write('year',r.year??t.avg);
  write('period',period(r));
  write('coverage',t.coverage(count(r.formed),count(r.scored),count(r.formed-r.scored)));
  $('result').replaceChildren(...[number(r.base),number(r.error),number(r.gain),span(r)]
    .flatMap((v,i)=>[el('dt',t.labels[i]),el('dd',v)]));
  write('switches',allocation(r,t,fmt));
  const pair=switched(state);
  $('changed').hidden=!pair;
  if(pair)write('changed',t.changed(range(...pair)));
  write('verdict',verdict(r,t));
  write('train',r.year?t.train(count(r.train),r.last):t.training);
  write('share',t.missingShare(period(r),number(r.missing_in),number(r.missing_out)));
  write('spread',t.spread(range(r.pick_low,r.pick_high),span(r)));
  write('error-case',t.errorCase(number(r.gain),range(r.error_low,r.error_high)));
  condition(r);
}

const timer=player({
  frames:()=>years(state),current:()=>state.year,
  show:year=>{state.year=year;remember();select()},
  status:running=>{write('play',running?t.pause:t.play);$('play').setAttribute('aria-pressed',String(running))}
});

function selector(id,options,current,heading,change) {
  write(id+'-name',heading);
  $(id).replaceChildren(choices(options.map(k=>[k,t[k]]),current,heading,key=>{
    change(key);
    remember();
    render();
    $(id).querySelector('[aria-pressed=true]').focus({preventScroll:true});
  }));
}
function comparisons() {
  const {number,count,signed}=fmt;
  write('answer-mean',t.crossSummary(years(state)[0],t[state.model],t[timings[state.lag]]));
  const rows=markets.map(market=>{
    const r=average(annual({...state,market}));
    return [t[market],count(r.scored)+' / '+count(r.formed),number(r.changed,1)+'%',number(r.gain),span(r)];
  });
  table('comparison',t.columns,rows);
  $('comparison').tBodies[0].rows[markets.indexOf(state.market)].className='current';
  table('delay',t.timingLabels,matched(state).map((r,i)=>[t[timings[i]],number(r.gain),span(r)]));
  $('delay').tBodies[0].rows[state.lag].className='current';
  const roll=influence(state);
  write('leave',t.leave(t[state.market],roll[0].excluded,signed(roll[0].rerank_low),signed(roll.at(-1).rerank_low)));
}

function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t={...captions[lang],...copy[lang]};
  fmt=format(lang);
  timer.pause();
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const id of ['rubric','title','answer','test','protocol','unit','mean','averaging','timing','outlier',
    'unknown','fixed','condition','recompute','positions','errors','interpretation','limits','data'])write(id,t[id]);
  write('read',t.rangeNote);
  write('timing-note',t.timingNote);
  selector('market',markets,state.market,t.market,market=>{state.market=market});
  selector('model',models,state.model,t.model,model=>{state.model=model});
  selector('lag',timings,timings[state.lag],t.lag,key=>{
    state.lag=timings.indexOf(key);
    if(state.year===2019&&state.lag)state.year=2020;
  });
  draw($('plot'),state,lang,year=>timer.seek(year));
  $('seek').setAttribute('aria-label',t.seek);
  $('seek').oninput=e=>timer.seek(years(state)[+e.target.value]??null);
  $('play').onclick=timer.toggle;
  $('shift').oninput=e=>{timer.pause();shift=+e.target.value;remember();condition(summary(state))};
  comparisons();
  select();
  write('methods',t.methods+' ↗');
  $('methods').href=topic('rankMethods',lang).href;
  document.querySelector('.pages').replaceChildren(...['korea','gross','cash','cashForecast','overview'].map(id=>{
    const item=topic(id,lang);
    return Object.assign(el('a',item.name),{href:item.href});
  }));
}
window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
