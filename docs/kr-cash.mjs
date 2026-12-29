import {player} from './playback.mjs';
import {topic} from './library.mjs';
import {el,choices} from './growth-plot.mjs';
import {copy} from './kr-copy.mjs';
import {korea} from './kr-evidence.mjs';
import {modes,view,sync,sample,forecasts,periods,years,summary,mean,bands,absence} from './kr-model.mjs';

const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value};
const state=view(new URLSearchParams(location.search));
let t,lang,locale;
const count=n=>n.toLocaleString(locale);
const fmt=(n,places=3)=>n.toLocaleString(locale,{minimumFractionDigits:places,maximumFractionDigits:places}).replace('-','−');
const signed=n=>(n>0?'+':'')+fmt(n);
const label=y=>y===null?t.avg:t.year(y);

function table(id,labels,rows) {
  const top=el('thead'),head=el('tr'),body=el('tbody');
  for (const text of labels)head.append(Object.assign(el('th',text),{scope:'col'}));
  top.append(head);
  for(const row of rows){
    const tr=el('tr');
    tr.append(Object.assign(el('th',row[0]),{scope:'row'}));
    row.slice(1).forEach((v,i)=>{
      const cell=el('td',v);
      cell.dataset.label=labels[i+1];
      tr.append(cell);
    });
    body.append(tr);
  }
  $(id).replaceChildren(top,body);
}

function paint(rows) {
  const chart=$('bars');
  chart.setAttribute('aria-label',t.seek);
  chart.replaceChildren();
  $('axis').replaceChildren(...[0,.2,.4,.6,.8].map(n=>el('span',fmt(n,1))));
  for(const r of rows) {
    const b=el('button');
    b.type='button';
    b.setAttribute('aria-label',[label(r.year),t.labels[0],fmt(r.gain),t.labels[1],fmt(r.flow_gain)].join(' · '));
    b.append(el('strong',r.year??t.mean));
    const tracks=el('span',undefined,'track'),values=el('span',undefined,'amount');
    for(const k of ['gain','flow_gain']){
      const bar=el('i');
      bar.style.width=r[k]/.8*100+'%';
      tracks.append(bar);
      values.append(el('span',fmt(r[k])));
    }
    b.append(tracks,values);
    b.onclick=()=>timer.seek(r.year);
    chart.append(b);
  }
  $('key').replaceChildren(...t.labels.map(key=>el('span',key)));
}

function correlation(rows) {
  write('intro',t.intro(signed(mean(rows,'raw')),signed(mean(rows,'partial'))));
  $('sides').replaceChildren(el('span',t.raw),el('span',t.partial));
  $('correlations').replaceChildren(...rows.map(r=>{
    const row=el('div');
    row.append(el('strong',r.year));
    const left=el('span'),right=el('span');
    for (const [element,n] of [[left,r.raw],[right,r.partial]]) {
      const bar=el('i');
      bar.style.width=Math.abs(n)/.22*100+'%';
      element.append(bar);
    }
    row.append(el('b',signed(r.raw)),left,right,el('b',signed(r.partial)));
    return row;
  }));
}

function remember(){
  const url=new URL(location.href);
  sync(url.searchParams,state);
  history.replaceState(null,'',url);
}

function update() {
  const r=summary(state), range=bands(state);
  [...$('bars').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(periods[i]===state.year)));
  $('seek').value=periods.indexOf(state.year);
  $('seek').setAttribute('aria-valuetext',label(r.year));
  write('year',r.year??t.mean);
  write('period',label(r.year));
  write('count',t.count(count(r.formed),count(r.scored)));
  $('losses').replaceChildren(...[r.base,r.extra,r.direct].flatMap((n,i)=>[el('dt',t.abbr[i]),el('dd',fmt(n))]));
  write('gap',t.gap(fmt(r.versus_gain)));
  write('train',r.year?t.train(r.last,count(r.train)):t.equal);
  const [a,b,c]=absence(state).map(count);
  write('lost',label(r.year)+' · '+(state.match==='name'
    ?t.lost(count(r.formed-r.scored),a,b,c):t.codeLost(count(r.formed-r.scored),a,c)));
  table('bounds',t.bounds,range.map(({low,high,gain},i)=>[t.pairs[i],signed(gain),signed(low),signed(high)]));
  write('why',(range[0].low<0?t.vulnerable:t.robust)+' '+(range[1].low>0?t.direct:t.fragility)+' '+(range[2].low>0?t.relative:t.crossed));
  write('versions',label(r.year)+' · '+t.versions(...[r.same,r.different,r.missing].map(count)));
}

const timer=player({
  frames:()=>years,current:()=>state.year,
  show:year=>{state.year=year;remember();update()},
  status:running=>{write('play',running?t.pause:t.play);$('play').setAttribute('aria-pressed',String(running))}
});

function render(){
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  locale=lang==='zh'?'zh-CN':'en-US';
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  timer.pause();
  renderAppearance(lang);
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const id of ['rubric','title','mode','chart','unit','read','context','stress','condition','rangeTitle','post',
    'changes','check','noRevision','mechanism','panel','coverage','expand','note','caution'])write(id,t[id]);
  $('match').replaceChildren(choices(modes.map(k=>[k,t[k]]),state.match,t.mode,match=>{
    state.match=match;
    remember();
    render();
    $('match').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  }));
  if(t.titleParts)$('title').replaceChildren(...t.titleParts.map(word=>el('span',word)));
  write('rule',state.match==='name'?t.identify:t.relaxed);
  const avg=summary({...state,year:null}),matched=sample(state);
  write('answer',t.answer(count(avg.scored),...[avg.base,avg.direct,avg.extra].map(n=>fmt(n,2))));
  $('seek').max=periods.length-1;
  $('seek').setAttribute('aria-label',t.seek);
  $('seek').oninput=e=>timer.seek(periods[+e.target.value]);
  $('play').onclick=timer.toggle;
  paint([...forecasts(state),avg]);
  correlation(matched);
  table('counts',t.totals,matched.map(r=>[r.year,
    ...[korea.coverage[r.year].status.ok,r.formed,r.scored,r.same,r.different,r.missing].map(count)]));
  write('detail-link',t.detail+' ↗');
  $('detail-link').href=topic('koreaMethods',lang).href;
  document.querySelector('.pages').replaceChildren(...['profitRanks','cashForecast','investing','cashCases','international','overview'].map(id=>{
    const item=topic(id,lang);
    return Object.assign(el('a',item.name),{href:item.href});
  }));
  update();
}
window.addEventListener('hashchange',render);
window.addEventListener('pagehide',timer.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)timer.pause()});
render();
