import {topic} from './library.mjs';
import {player} from './playback.mjs';
import {choices,el} from './growth-plot.mjs';
import {table} from './research-table.mjs';
import {japan} from './jp-evidence.mjs';
import {copy} from './jp-copy.mjs';
import {view,sync,yearRows,years,sum,scale,clockModes,deadline} from './jp-model.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const state=view(new URLSearchParams(location.search));
let lang,t,locale;
const count=n=>n.toLocaleString(locale);
const fields=(row,keys)=>keys.map(k=>count(row[k]));
const percentage=(x,n)=>n?(x/n).toLocaleString(locale,{style:'percent',maximumFractionDigits:1}):'—';
const sumField=k=>sum(japan.fiscal,k);

function storeView(){
  const url=new URL(location.href);
  sync(url.searchParams,state);
  history.replaceState(null,'',url);
}

function draw(){
  $('key').replaceChildren(...t.keys.map(label=>el('span',label)));
  $('axis').replaceChildren(...[0,.25,.5,.75,1].map(x=>el('span',count(x*scale))));
  $('bars').setAttribute('aria-label',t.seek);
  $('bars').replaceChildren(...yearRows.map(r=>{
    const {weekday}=deadline({year:r.year});
    const day=t.weekdays[weekday];
    const b=el('button'),track=el('span',undefined,'track'),values=el('span',undefined,'values');
    b.type='button';
    b.setAttribute('aria-label',[t.date(r.year,day),t.keys[0],r.pre_close,t.keys[1],r.after].join(' · '));
    for(const amount of [r.pre_close,r.after]){
      const bar=el('i');
      bar.style.width=amount/scale*100+'%';
      track.append(bar);
      values.append(el('span',count(amount)));
    }
    b.append(el('strong',r.year),el('b',day),track,values);
    b.onclick=()=>timer.seek(r.year);
    return b;
  }));
}

function update(){
  const {row:r,weekday,weekend,time,late,earlier}=deadline(state);
  const i=years.indexOf(r.year);
  const date=t.date(r.year,t.weekdays[weekday]);
  [...$('bars').children].forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  $('seek').value=i;
  $('seek').setAttribute('aria-valuetext',date);
  write('year',r.year);
  write('period',date);
  write('notYet',weekend||!r.march_only?'':t.notYet(time));
  write('late',weekend?t.weekend:r.march_only?t.fraction(count(late),count(r.march_only)):t.none);
  write('meaning',weekend?t.dayOff:r.march_only?t.time(time,count(earlier)):t.empty);
  $('cut').replaceChildren(...[r.march90,r.march3,r.march-r.march3].flatMap((n,i)=>[
    el('dt',t.cut[i]),el('dd',count(n))
  ]));
  write('total',t.total(count(r.march)));
}

const timer=player({
  frames:()=>years,current:()=>state.year,
  show:year=>{state.year=year;storeView();update()},
  status:active=>{write('play',active?t.pause:t.play);$('play').setAttribute('aria-pressed',String(active))}
});

function coverage(){
  const {totals,calendar,fiscal,links,pilot}=japan;
  const june=sum(yearRows,'march_only'),late=sum(yearRows,'after');
  write('combined',t.combined(count(sum(yearRows,'march')),count(june),count(late),percentage(late,june)));
  write('other',t.other(count(sumField('month_only')),count(sumField('day_only'))));
  table('timing',t.timing,fiscal.map(r=>[r.year,...fields(r,['standard','day90','month3','day_only','month_only'])]));
  write('horizon',t.horizon(count(sumField('followed')),count(sumField('changed365')),
      count(sumField('standard')-sumField('followed')),percentage(sumField('changed365'),sumField('followed'))));
  table('follow',t.follow,fiscal.map(r=>[r.year,count(r.followed),count(r.changed365),percentage(r.changed365,r.followed)]));
  write('parent',t.parent(count(links.matched),count(links.affected),count(totals.corrections-links.matched)));
  write('intro',t.intro(...fields(totals,['days','records','originals','documents'])));
  table('sources',t.sources,calendar.map(r=>[r.year,...fields(r,['days','records','originals','amendments','eligible'])]));
  write('directory',t.directory(...fields(totals,['directory','eligible','issuers','periods','issuer_years','ten'])));
  write('readings',t.readings(...fields(pilot,['pairs','domestic','consolidated','standalone','facts'])));
}

function render(){
  lang=location.hash==='#zh'?'zh':'en';
  locale=lang==='zh'?'zh-CN':'en-US';
  t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  timer.pause();
  renderAppearance(lang);
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const id of ['rubric','title','chart','rule','read','mode','limit','wide','explain','edits','same',
    'change','data','byYear','window','sample','missing','pilot','scope','source','credit'])write(id,t[id]);
  if(t.titleParts)$('title').replaceChildren(...t.titleParts.map(v=>el('span',v)));
  const example=deadline({year:2023,clock:'open'}).row;
  write('answer',t.answer(count(example.march_only),count(example.after)));
  $('clock').replaceChildren(choices(clockModes.map(k=>[k,t[k]]),state.clock,t.mode,clock=>{
    timer.pause();
    state.clock=clock;
    storeView();
    [...$('clock').querySelectorAll('button')].forEach((b,i)=>b.setAttribute('aria-pressed',String(clockModes[i]===clock)));
    update();
  }));
  $('seek').max=years.length-1;
  $('seek').setAttribute('aria-label',t.seek);
  $('seek').oninput=e=>timer.seek(years[+e.target.value]);
  $('play').onclick=timer.toggle;
  draw();
  update();
  coverage();
  write('detail-link',t.detail+' ↗');
  $('detail-link').href=topic('japanMethods',lang).href;
  document.querySelector('.pages').replaceChildren(...['japanReview','profitRanks','vintage','revenueGap','korea','coverage','international','overview'].map(key=>{
    const entry=topic(key,lang);
    return Object.assign(el('a',entry.name),{href:entry.href});
  }));
}

window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
