import {el,choices} from './growth-plot.mjs';
import {copy} from './rd-selection-copy.mjs';
import {years,rules,detail,yearData,sync} from './rd-selection-model.mjs';
import {format} from './rank-model.mjs';

// Position is a count, never a link between two firms.
function panel(title,t,sh,sz,fmt){
  const pane=el('div',undefined,'venue-list');
  pane.append(el('b',title));
  const totals=el('div',undefined,'venue-totals');
  for(const [i,n] of [sh,sz].entries()){
    const item=el('span',t.cities[i]);
    item.append(el('strong',fmt.count(n)));
    totals.append(item);
  }
  const seats=el('div',undefined,'venue-seats');
  seats.setAttribute('aria-hidden','true');
  for(let i=0;i<sh+sz;i++)seats.append(el('i',undefined,i<sh?'sh':'sz'));
  pane.append(totals,seats);
  return pane;
}

export function mount(root,state,lang,front,onSelect) {
  const t=copy[lang],fmt=format(lang);
  const controls=el('div',undefined,'venue-actions');
  const title=el('h2',t.chart);
  title.id='measure';
  const periods=choices(years.map(y=>[y,y]),state.year,t.years,year=>select({year}));
  periods.id='list-periods';
  const options=choices(rules.map((rule,i)=>[rule,t.terms[i]]),state.rule,t.choice,rule=>select({rule}));
  options.id='list-rules';
  controls.append(periods,options);
  const holder=el('div',undefined,'venue-lists');
  const note=el('figcaption'),read=el('span'),launch=el('a',t.open);
  note.append(read);
  if(front)note.append(launch);
  const outcome=el('div',undefined,'venue-result');
  outcome.setAttribute('aria-live','polite');
  root.className='venue-plot';
  root.replaceChildren(title,controls,holder,note,outcome);

  function select(change){
    Object.assign(state,change);
    const url=new URL(location.href);
    sync(url.searchParams,state,front);
    history.replaceState(null,'',url);
    update();
  }
  function update(){
    const data=yearData(state);
    const {slots,sh,sz,d,count}=data;
    for(const [buttons,items,key] of [[periods,years,'year'],[options,rules,'rule']]){
      [...buttons.children].forEach((b,i)=>b.setAttribute('aria-pressed',String(items[i]===state[key])));
    }
    holder.replaceChildren(...sh.map((n,i)=>panel(i?t.yes:t.no,t,n,sz[i],fmt)));
    read.textContent=t.dot(fmt.count(slots));
    launch.href=detail(state,lang);
    outcome.textContent=t.outcome(fmt.count(count),fmt.range(d.rerank_low,d.rerank_high));
    onSelect(data,launch.href);
  }
  update();
  return {seek:year=>select({year})};
}
