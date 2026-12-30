import {el,choices} from './growth-plot.mjs';
import {topic} from './library.mjs';
import {copy} from './pair-copy.mjs';
import {markets,years,ticks,position,result,format,link,sync} from './pair-model.mjs';

function axis(){
  const frame=el('span',undefined,'pair-scale');
  frame.setAttribute('aria-hidden','true');
  for(const tick of ticks){
    const value=el('span',tick+'%');
    value.style.left=position(tick)+'%';
    frame.append(value);
  }
  return frame;
}
function track({rate,low,high}){
  const line=el('span',undefined,'pair-track');
  line.setAttribute('aria-hidden','true');
  const range=el('i'),marker=el('b');
  range.style.left=position(low)+'%';
  range.style.width=position(high)-position(low)+'%';
  marker.style.left=position(rate)+'%';
  line.append(range,marker);
  return line;
}

export function draw(root,state,lang,chooseYear,chooseMarket){
  const front=!chooseMarket, t=copy[lang],fmt=format(lang);
  const heading=el('div',undefined,'figure-top');
  const title=el('h2',t.measure);
  title.id='measure';
  const periods=choices([null,...years].map(y=>[y,y??t.all]),state.year,t.time,y=>{
    chooseYear(y);
    root.querySelector('.choices [aria-pressed=true]').focus({preventScroll:true});
  });
  const context=el('div',t.period(state.year),'pair-period');
  context.setAttribute('aria-live','polite');
  heading.append(title,periods);
  const keys=el('div',undefined,'pair-row pair-keys');
  keys.setAttribute('aria-hidden','true');
  keys.append(el('span'),axis(),el('span',t.known),el('span',t.possible));
  const plot=el('div',undefined,'pair-plot');
  plot.setAttribute('role','group');
  plot.setAttribute('aria-label',front?t.measure:t.market);
  for(const m of markets){
    const row=el(front?'a':'button',undefined,'pair-row');
    const r=result(m,state.year),name=el('span',t[m],'pair-market');
    const known=fmt.count(r.known)+' / '+fmt.count(r.total);
    const rate=fmt.rate(r.rate),interval=fmt.range(r.low,r.high);
    row.setAttribute('aria-label',[t.action+' '+t[m],t.known+' '+rate,t.possible+' '+interval,t.sample+' '+known].join(', '));
    const outcome=el('span',interval,'pair-interval');
    outcome.append(el('span',t.complete+' '+known));
    row.append(name,track(r),el('span',rate,'pair-rate'),outcome);
    if(front)row.href=link(m,state.year,lang);
    else{
      row.type='button';
      row.setAttribute('aria-pressed',String(m===state.market));
      row.onclick=()=>{
        chooseMarket(m);
        root.querySelector('.pair-row[aria-pressed=true]').focus({preventScroll:true});
      };
    }
    plot.append(row);
  }
  const caption=el('figcaption',t.note);
  if(front)caption.append(Object.assign(el('a',t.open),{href:link('CN',state.year,lang)}));
  root.className='pair-chart';
  root.replaceChildren(heading,context,keys,plot,caption);
}

export function cover(root,state,lang){
  const t=copy[lang],fmt=format(lang),us=result('US',null);
  document.querySelector('.lead').dataset.feature='pairs';
  const $=id=>document.getElementById(id);
  $('section').textContent=t.section;
  $('issue-link').textContent=t.issue;
  $('headline').textContent=t.title;
  $('intro').textContent=t.deck(fmt.rate(result('CN',null).rate),fmt.count(us.total),fmt.count(us.missing));
  $('follow').textContent=t.previous;
  $('follow').href='index.html?story=selection#'+lang;
  $('newer').hidden=false;
  $('newer').textContent='08 · '+topic('profitSpreads',lang).name+' →';
  $('newer').href='index.html#'+lang;
  function update(year){
    state.year=year;
    const url=new URL(location.href);
    sync(url.searchParams,state,true);
    url.searchParams.set('story','pairs');
    history.replaceState(null,'',url);
    paint();
  }
  function paint(){
    for(const id of ['issue-link','headline'])$(id).href=link('CN',state.year,lang);
    draw(root,state,lang,update);
  }
  paint();
}
