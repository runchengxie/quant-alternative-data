import {el,choices} from './growth-plot.mjs';
import {copy} from './spread-copy.mjs';
import {markets,years,series,switches,link,labels,sync} from './spread-model.mjs';

function bar(value,scale,side,fmt) {
  const track=el('span',undefined,'loss-track '+side);
  const width=value*100/scale;
  const bar=el('i');
  bar.style.width=width+'%';
  const number=el('span',fmt.rate(value));
  number.style.left=width+'%';
  track.append(bar,number);
  return track;
}

export function draw(root,state,lang,pickYear,pickMarket) {
  const t=copy[lang],fmt=labels(lang),{year,all}=state;
  const scale=all?80:40,front=!pickMarket;
  const heading=el('div',undefined,'figure-top');
  const title=el('h2',t.measure(all));
  title.id='measure';
  const dates=choices([null,...years].map(y=>[y,y??t.all]),year,t.time,y=>{
    pickYear(y);
    root.querySelector('.choices [aria-pressed=true]')?.focus({preventScroll:true});
  });
  heading.append(title,dates);
  const legend=el('div',undefined,'growth-legend');
  legend.append(el('strong',t.period(year)),el('span',t.left,'high'),el('span',t.right,'low'));
  const titleRow=el('div',undefined,'loss-row loss-head');
  const axis=el('span',undefined,'loss-axis');
  for(let i=0;i<=4;i++){
    const marker=el('span',(i*scale/4)+'%');
    marker.style.left=i*25+'%';
    axis.append(marker);
  }
  titleRow.append(el('span'),axis,el('span',t.complete));
  titleRow.setAttribute('aria-hidden','true');
  const plot=el('div',undefined,'loss-plot');
  plot.setAttribute('role','group');
  plot.setAttribute('aria-label',t.market);
  for(const market of markets){
    const r=switches(series(market,year),all);
    const row=el(front?'a':'button',undefined,'loss-row');
    const bars=el('span',undefined,'loss-bars');
    const counts=fmt.count(r.known)+' / '+fmt.count(r.total);
    bars.setAttribute('aria-hidden','true');
    bars.append(bar(r.cashRate,scale,'cash-first',fmt),bar(r.peerRate,scale,'profit-first',fmt));
    row.append(el('span',t[market],'loss-market'),bars,el('span',counts,'loss-count'));
    row.setAttribute('aria-label',[t[market],t.measure(all),t.left+' '+fmt.rate(r.cashRate),
      t.right+' '+fmt.rate(r.peerRate),t.complete+' '+counts].join(', '));
    if(front)row.href=link({...state,market},lang);
    else{
      row.type='button';
      row.setAttribute('aria-pressed',String(market===state.market));
      row.onclick=()=>{
        pickMarket(market);
        root.querySelector('.loss-row[aria-pressed=true]')?.focus({preventScroll:true});
      };
    }
    plot.append(row);
  }
  const caption=el('figcaption',t.chartNote);
  if(front)caption.append(Object.assign(el('a',t.open),{href:link(state,lang)}));
  root.className='loss-chart';
  root.replaceChildren(heading,legend,titleRow,plot,caption);
}

export function cover(root,state,lang){
  const t=copy[lang],$=id=>document.getElementById(id);
  document.querySelector('.lead').dataset.feature='loss';
  $('section').textContent=t.area;
  $('issue-link').textContent=t.issue;
  $('headline').textContent=t.title;
  $('intro').textContent=t.deck;
  $('follow').textContent=t.previous;
  $('follow').href='index.html?story=pairs#'+lang;
  $('newer').hidden=true;
  function paint(){
    for(const id of ['issue-link','headline'])$(id).href=link(state,lang);
    draw(root,state,lang,y=>{
      state.year=y;
      const url=new URL(location.href);
      sync(url.searchParams,state,true);
      history.replaceState(null,'',url);
      paint();
    });
  }
  paint();
}
