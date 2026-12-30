import {topic} from './library.mjs';
import {player} from './playback.mjs';
import {choices,el} from './growth-plot.mjs';
import {table} from './research-table.mjs';
import {format} from './rank-model.mjs';
import {samples,years,methods,total,places,view,sync,mean,difference,ties} from './jp-reviews-model.mjs';
import {copy} from './jp-reviews-copy.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const state=view(new URLSearchParams(location.search));
let lang,t,fmt,selected=0,block;
const percent=n=>fmt.number(n,2)+'%';
const probability=v=>v>0&&v<.00005?'<0.005%':percent(v*100);

function save(){
  const u=new URL(location.href);
  sync(u.searchParams,state);
  history.replaceState(null,'',u);
}

const timer=player({
  frames:()=>years,current:()=>state.year,
  show:y=>{state.year=y;save();update()},
  status:active=>{
    write('play',active?t.pause:t.play);
    $('play').setAttribute('aria-pressed',String(active));
  }
});

function chart(){
  $('keys').replaceChildren(...t.keys.map(v=>el('span',v)));
  $('bars').setAttribute('aria-label',t.years);
  $('bars').replaceChildren(...samples.map(row=>{
    const models=row.forecasts[state.gap].models;
    const b=el('button'),bars=el('span',undefined,'pair'),values=el('span',undefined,'scores');
    const description=[row.year];
    b.type='button';
    for(const [i,m] of [models.constant,models.history].entries()){
      const bar=el('i');
      bar.style.width=m.precision*5+'%';
      bars.append(bar);
      const value=fmt.number(m.precision,2);
      values.append(el('span',value));
      description.push(t.keys[i]+' '+value);
    }
    b.setAttribute('aria-label',description.join(' · '));
    b.append(el('strong',row.year),bars,values);
    b.onclick=()=>timer.seek(row.year);
    return b;
  }));
}

function performance(row){
  const avg=mean(state.gap),series=selected?row.forecasts[state.gap].models:avg;
  const {number,signed,count}=fmt;
  const until=row.year-1-state.gap;
  write('cutoff',t.cutoff(row.year,until,until+1,count(row.forecasts[state.gap].trained)));
  table('performance',t.heads,methods.map((k,i)=>{
    const r=series[k];
    return [t.methodsList[i],number(r.precision,3),r.recall===null?'—':percent(r.recall),
      number(r.loss,6),percent(r.replaced)];
  }));
  $('performance').tBodies[0].rows[methods.indexOf('both')].classList.add('main');
  write('headline',t.headline(signed(difference(avg)),signed(difference(mean(state.gap,2025)))));
  table('stability',t.omitted,years.map(y=>{
    const v=mean(state.gap,y);
    return [y,number(v.history.precision),number(v.both.precision),signed(difference(v))];
  }));
  for(const [name,index] of [['periods',selected],['gaps',state.gap]])
    [...$(name).querySelectorAll('button')].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
}

function chance(n){
  const index=n-block.low;
  [...$('histogram').children].forEach((e,i)=>e.classList.toggle('active',i===index));
  write('label',t.label(n));
  $('pick').setAttribute('aria-valuetext',t.label(n));
  write('tieYear',t.tieYear(state.year));
  write('chance',probability(block.prob[index]));
  $('chance').setAttribute('aria-label',t.chance(n)+' · '+probability(block.prob[index]));
}

function histogram(row){
  const {count,number}=fmt;
  block=ties(row,state.gap);
  const {low,high,slots,first,n,hits,take,expected,prob}=block;
  const tallest=Math.max(...prob);
  const mode=prob.indexOf(tallest)+low;
  write('example',t.example(row.year,...[n,take,hits,first,slots].map(count)));
  $('histogram').replaceChildren(...prob.map(v=>{
    const bar=el('i');
    bar.style.height=(v/tallest)*100+'%';
    return bar;
  }));
  $('ticks').replaceChildren(...[low,high].map(v=>el('span',count(v))));
  const pick=$('pick');
  pick.min=low;pick.max=high;pick.value=mode;
  pick.oninput=()=>{timer.pause();chance(Number(pick.value))};
  chance(mode);
  write('estimate',t.estimate(number(expected,2),probability(tallest)));
  write('limits',t.limits(low,high));
}

function update(){
  const index=years.indexOf(state.year),row=samples[index];
  const history=row.forecasts[state.gap].models.history;
  const {count,number}=fmt,n=places(row);
  $('seek').value=index;
  $('seek').setAttribute('aria-valuetext',t.sample(row.year));
  write('year',row.year);
  [...$('bars').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
  write('sample',t.sample(row.year));
  write('budget',t.budget(count(row.eligible),count(n),count(row.events)));
  write('found',number(n*history.precision/100,2)+' / '+count(row.events));
  write('follow',t.follow(number(n*history.precision/100,2),count(row.events)));
  write('missing',t.missing(number(100-history.recall,1)));
  [...$('coverage').tBodies[0].rows].forEach((tr,i)=>tr.classList.toggle('current',i===index));
  performance(row);
  histogram(row);
}

function render(){
  lang=location.hash==='#zh'?'zh':'en';t=copy[lang];fmt=format(lang);
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  timer.pause();
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['rubric','title','compare','how','definition','clock','loss','omit','keep','equal','explain',
    'basis','scope','timing','warning','methods','ledger'])write(key,t[key]);
  const {number,count}=fmt;
  const avg=mean(),n=count(total(samples,r=>r.eligible));
  write('answer',t.answer(n,number(avg.constant.precision,2),number(avg.history.precision,2)));
  write('shift',t.shift(count(total(samples,r=>r.counts.shift[0])),n,count(total(samples,r=>r.counts.shift[1]))));
  $('seek').max=years.length-1;
  $('seek').setAttribute('aria-label',t.years);
  $('seek').oninput=e=>timer.seek(years[+e.target.value]);
  $('play').onclick=timer.toggle;
  $('gaps').replaceChildren(choices(t.gaps.map((s,i)=>[i,s]),state.gap,t.gapLabel,gap=>{
    timer.pause();state.gap=gap;save();chart();update();
  }));
  $('periods').replaceChildren(choices(t.periods.map((s,i)=>[i,s]),selected,t.period,v=>{
    timer.pause();selected=v;performance(samples[years.indexOf(state.year)]);
  }));
  table('coverage',t.columns,samples.map(r=>[r.year,...[r.march,r.late,r.no_prior,r.already,r.eligible,r.events].map(count)]));
  chart();update();
  $('methods').href=topic('japanReviewMethods',lang).href;
  $('ledger').href=topic('japan',lang).href;
  document.querySelector('.pages').replaceChildren(...['japan','profitRanks','sales','inventory','coverage','overview'].map(k=>{
    const item=topic(k,lang);
    return Object.assign(el('a',item.name),{href:item.href});
  }));
}

window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
