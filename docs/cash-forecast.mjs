import {choices,el} from './growth-plot.mjs';
import {player} from './playback.mjs';
import {cashLink} from './cash-model.mjs';
import {topic} from './library.mjs';
import {boundary,contrast,historyFor,preview,ruleFor,scopeChange,screen,span,stats,studyLink,summary,tableFor,view,years} from './cash-study.mjs';
import {copy} from './cash-forecast-copy.mjs';

const $=id=>document.getElementById(id);
const state=view(new URLSearchParams(location.search));
let t,lang;
const link=(label,href)=>{
  const a=el('a',label);
  a.href=href;
  return a;
};
const related=k=>{
  const r=topic(k,lang);
  return link(r.name+(r.external?' ↗':' →'),r.href);
};
const fmt=(v,digits=0)=>new Intl.NumberFormat(lang==='zh'?'zh-CN':'en-US',{
  minimumFractionDigits:digits,maximumFractionDigits:digits
}).format(v);
const error=v=>fmt(v,state.market==='replay'?4:3);
const signed=v=>(v>0?'+':v<0?'−':'')+error(Math.abs(v));
const reason=r=>r.paired<30?t.short:t.early;
const playback=player({
  frames:()=>years,current:()=>state.year,
  show:year=>{state.year=year;select()},
  status:running=>{
    $('play').textContent=running?t.pause:t.play;
    $('play').setAttribute('aria-pressed',String(running));
    $('result').setAttribute('aria-live',running?'off':'polite');
    $('extra-detail').setAttribute('aria-live',running?'off':'polite');
  }
});

function controls(id,items,current,label,onPick){
  $(id).replaceChildren(choices(items,current,label,value=>{
    playback.pause();
    onPick(value);
    draw();
    $(id).querySelector('[aria-pressed=true]').focus({preventScroll:true});
  }));
}
function plot(all,which){
  const labels=[t.year,t.n,'',t.pp];
  const axis=labels.map(s=>el('span',s));
  axis[2].className='scale';
  axis[2].append(el('b','−'+fmt(boundary,1)),el('b','0'),el('b','+'+fmt(boundary,1)));
  $('axis').replaceChildren(...axis);
  $('years').replaceChildren(...[summary(all),...all].map(r=>{
    const b=el('button');
    b.value=r.year??'';
    const title=el('span',r.year??t.mean);
    const n=el('span',fmt(r.paired));
    const d=span(r,which);
    if(d){
      const track=el('span','','track');
      const bar=el('i','',d.pp<0?'worse':'better');
      bar.style.left=d.left+'%';
      bar.style.width=(d.right-d.left)+'%';
      track.setAttribute('aria-hidden','true');
      track.append(bar);
      b.append(title,n,track,el('b',signed(d.pp)));
      b.setAttribute('aria-label',[title.textContent,t.n+' '+n.textContent,t.pairs[which],signed(d.pp)+' '+t.pp].join(' · '));
    } else {
      b.className='missing';
      b.append(title,n,el('span',reason(r)));
    }
    b.onclick=()=>playback.seek(r.year);
    return b;
  }));
}

function focusResult(all,selected){
  const r=selected??summary(all);
  const issue=t.result(t[state.market],r.year);
  const box=$('result');
  box.replaceChildren(el('h3',issue));
  const d=span(r,state.test);
  if(!d){
    box.append(el('div',t.unscored,'not-ready'),el('p',r.paired<30?t.small(r.paired):t.notReady(r.train_years)));
    return;
  }
  const label=d.pp>0?t.reduced:d.pp<0?t.increased:t.unchanged;
  const value=el('div',error(Math.abs(d.pp)),'estimate');
  value.append(el('span',' '+t.pp));
  box.append(el('p',t.pairs[state.test]),el('div',label,'direction'),value);
  const errors=el('dl');
  for(const [k,model] of Object.entries(t.models)){
    const cls=contrast[state.test].includes(k)?'in-use':'';
    errors.append(el('dt',model,cls),el('dd',error(r[k]*100),cls));
  }
  box.append(errors,el('p',t.lower),el('p',selected?t.annualN(fmt(r.paired))+' '+t.training(r.train_end):
    t.scope(fmt(r.paired),r.count)));
}

function leaveOut(all){
  const s=stats(all,state.test);
  $('repeat').textContent=t.pairs[state.test]+' · '+t.repeat;
  $('omissions').replaceChildren(...s.omissions.map(({year,mean})=>{
    const cell=el('div');
    cell.append(el('span',t.omit(year)),el('b',signed(mean)));
    return cell;
  }));
  const values=el('div',signed(s.low)+' … '+signed(s.high),'interval');
  $('range').replaceChildren(el('h3',t.range+' · '+t.pp),values,el('p',t.fraction(s.wins,s.n)),
    el('p',s.low<0&&s.high>0?t.flip:t.stable));
}

function coverage(all,r){
  const {market}=state;
  $('select-year').value=r.year;
  const isUS=market!=='CN';
  const ids=isUS?['universe','dated','all_three','complete']:['universe','dated','reported','complete'];
  const labels=[...t.coverage[market],...t.steps];
  $('coverage').replaceChildren(...[...ids,'formed','observed','paired'].map((k,i)=>{
    const li=el('li');
    li.append(el('span',labels[i]),el('b',fmt(r[k])));
    return li;
  }));
  const detail=t.availability(...['inventory','receivables','payables'].map(k=>fmt(r[k])));
  $('item-counts').textContent=detail+(isUS?' '+t.usScope(fmt(r.reported)):'');
  const yearsUsed=historyFor(all,r.year).map(y=>y.year).join(lang==='zh'?'、':', ');
  const history=$('history');
  history.replaceChildren(el('h3',t.fit),el('p',yearsUsed?t.history(r.year,yearsUsed,fmt(r.train_n)):t.noTraining),
    el('p',t.time(r.year,r.year-2)),el('p',t.months));
  $('timing').textContent=t.timing[market];
  if(market==='replay'){
    $('filings').replaceChildren(link(t.bulk,'https://www.sec.gov/search-filings/edgar-application-programming-interfaces'),
      related('forecastMethods'));
    return;
  }
  const source=isUS?link(t.dover,'https://www.sec.gov/Archives/edgar/data/29905/000002990525000006/dov-20241231.htm'):
    link(t.precision,'https://static.cninfo.com.cn/finalpage/2024-03-30/1219465099.PDF#page=166');
  $('filings').replaceChildren(source,related(isUS?'vintage':'reading'));
}

function clocks(){
  const visible=state.market==='replay';
  $('joint-control').hidden=$('joint-section').hidden=!visible;
  if(!visible)return;
  const policy=ruleFor(state);
  $('joint-label').textContent=t.ruleTitle;
  $('joint').replaceChildren(...Object.entries(t.rules).map(([k,text])=>new Option(text,k)));
  $('joint').value=policy;
  $('joint').onchange=e=>{playback.pause();screen(state,e.target.value);draw()};
  $('joint-note').textContent=t.explain[policy];
  $('clock-title').textContent=t.clockTitle;
  $('clock-intro').textContent=t.clockIntro;
  $('extra-title').textContent=t.comparisonTitle;
  $('extra-caption').textContent=t.clocks;
  $('extra-key').replaceChildren(el('span',t.historyKey,'old-sample'),el('span',t.scoreKey,'new-sample'));
  const max=Math.max(...preview.flatMap(r=>[r.train,r.paired]));
  $('extra-bars').replaceChildren(...preview.map(r=>{
    const b=el('button');
    b.type='button';
    b.value=r.year;
    b.setAttribute('aria-label',[r.year,t.historyKey,r.train,t.scoreKey,r.paired].join(' · '));
    b.append(el('strong',r.year));
    for(const [k,cls] of [['train','old-sample'],['paired','new-sample']]){
      const line=el('span'),ink=el('i','',cls);
      ink.style.width=(max?r[k]*100/max:0)+'%';
      line.append(ink);
      b.append(line,el('b',fmt(r[k])));
    }
    b.onclick=()=>playback.seek(r.year);
    return b;
  }));
  $('peer-story').textContent=t.peerStory;
  const source=topic('jointMethods',lang);
  $('joint-method').replaceChildren(link(t.jointSource+' ↗',source.href));
}

function clockDetail(year){
  const r=preview.find(d=>d.year===year);
  for(const b of $('extra-bars').children)b.setAttribute('aria-pressed',String(Number(b.value)===year));
  const detail=$('extra-detail');
  detail.replaceChildren(el('h3',t.detailYear(year)));
  if(!r){detail.append(el('p',t.trainingOnly));return}
  const list=el('dl');
  [r.train,r.formed,r.paired].forEach((v,i)=>list.append(el('dt',t.detailRows[i]),el('dd',fmt(v))));
  const movement=scopeChange('dated',year);
  detail.append(list,el('p',movement.outcome?t.absent:r.paired?t.observed:t.reused));
}

function select(){
  const all=tableFor(state);
  const active=all.find(row=>row.year===state.year);
  const url=studyLink(state,lang);
  if(location.pathname.endsWith('/cash-forecast.html'))history.replaceState(history.state,'',url);
  document.title=t[state.market]+' · '+(state.year?state.year+' · ':'')+t.title+' · Filing Atlas';
  const period=state.year??t.mean;
  $('scrub').value=state.year??years[0]-1;
  $('scrub').setAttribute('aria-valuetext',period);
  $('current').textContent=period;
  for(const b of $('years').children)b.setAttribute('aria-pressed',String(b.value===String(state.year??'')));
  focusResult(all,active);
  coverage(all,active??all.at(-1));
  if(state.market==='replay')clockDetail(state.year??years.at(-1));
}

function draw(){
  const all=tableFor(state);
  for(const id of ['market','sample-market']){
    controls(id,['CN','US','replay'].map(k=>[k,t[k]]),state.market,t.market,key=>{
      if(key!==state.market)screen(state,key==='replay'?'legacy':'all');
      state.market=key;
    });
  }
  controls('comparison',Object.entries(t.contrasts),state.test,t.comparison,id=>{state.test=id});
  $('check').hidden=state.market!=='US';
  $('exclude-label').textContent=t.excludeLabel;
  $('exclude').checked=state.exclude;
  clocks();
  $('reading').textContent=state.market==='replay'?{
    all:t.includingShared,legacy:t.readings.replay,ever:t.wideReading,dated:t.datedReading
  }[ruleFor(state)]:t.readings[state.market];
  plot(all,state.test);
  leaveOut(all);
  select();
}

function render(){
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  playback.pause();
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const id of ['rubric','title','answer','test','target','guide','sensitivity','sample','investor',
                    'interpret','limits'])$(id).textContent=t[id];
  $('select-label').textContent=t.selectLabel;
  $('scrub').setAttribute('aria-label',t.control);
  $('scrub').min=years[0]-1;
  $('scrub').max=years.at(-1);
  $('scrub').oninput=e=>playback.seek(+e.target.value<years[0]?null:+e.target.value);
  $('play').onclick=playback.toggle;
  $('select-year').replaceChildren(...years.map(y=>new Option(y,y)));
  $('select-year').onchange=e=>playback.seek(+e.target.value);
  $('exclude').onchange=e=>{playback.pause();state.exclude=e.target.checked;draw()};
  $('links').replaceChildren(link(t.example,cashLink('lenovo',2023,lang)),link(t.previous,topic('cash',lang).href));
  $('leave-note').textContent=t.leaveNote;
  $('omissions').setAttribute('aria-label',t.remaining+' · '+t.pp);
  $('methods').replaceChildren(related('forecastMethods'),link(t.paper,
    'https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows'));
  document.querySelector('.pages').replaceChildren(...['cashCases','korea','investing','sales','overview'].map(related));
  draw();
}
window.addEventListener('hashchange',render);
for(const e of ['pagehide','beforeprint'])window.addEventListener(e,playback.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)playback.pause()});
render();
