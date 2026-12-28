import {choices,el} from './growth-plot.mjs';
import {issuerName} from './rd-companies.mjs';
import {firms,plotFor,fmt,detailLink} from './inventory-model.mjs';
import {copy} from './inventory-copy.mjs';

export function drawPlot(root,state,lang,change,landing=false) {
  const t=copy[lang], measure=state.metric==='sales'?'%':t.pp;
  const {ticks,series}=plotFor(state.id,state.metric);
  const label=el('div',undefined,'figure-top'), head=el('b',t.figure);
  head.id='measure';
  const firm=el('select');
  firm.setAttribute('aria-label',t.select);
  firm.replaceChildren(...firms.map(id=>new Option(issuerName(id,lang),id)));
  firm.value=state.id;
  firm.onchange=()=>change({id:firm.value},'select');
  const metrics=choices([['sales',t.sales],['margin',t.margin]],state.metric,t.figure,
    metric=>change({metric},'.choices [aria-pressed=true]'));
  label.append(head,firm,metrics);
  const legend=el('div',undefined,'growth-legend');
  legend.append(el('span',t.build,'high'),el('span',t.other,'low'));
  if(state.metric==='margin')legend.append(el('small',t.marginNote));
  if(series.some(r=>r.value===null))legend.append(el('small','× '+t.policy));
  const plot=el('div',undefined,'stock-plot'), lines=el('div',undefined,'stock-guides');
  lines.setAttribute('aria-hidden','true');
  for(const {value,bottom} of ticks) {
    const rule=el('span',undefined,value===0?'zero':'');
    rule.style.bottom=bottom+'%';
    rule.append(el('b',fmt(value,0)+(bottom===100&&state.metric==='sales'?measure:'')));
    lines.append(rule);
  }
  plot.append(lines);
  const cols=el('div',undefined,'stock-bars');
  for(const r of series) {
    const b=el('button'),column=el('span',undefined,'stock-column');
    b.type='button';
    b.setAttribute('aria-pressed',String(r.year===state.year));
    b.onclick=()=>change({year:r.year},'.stock-bars [aria-pressed=true]');
    const category=r.value===null?t.policy:t.groups[r.group];
    const accessible=t.base(r.year)+' · '+category+(r.value===null?'':' · '+t[state.metric]+' '+fmt(r.value,2,true)+measure);
    b.setAttribute('aria-label',accessible);
    b.title=accessible;
    if(r.value===null) {
      const cross=el('b','×','disrupted');
      cross.style.bottom=ticks.find(t=>t.value===0).bottom+'%';
      column.append(cross);
    } else {
      const bar=el('i',undefined,r.group==='both'?'high':'low');
      bar.style.bottom=r.bottom+'%';
      bar.style.height=r.height+'%';
      const num=el('b',fmt(r.value,1,true),r.value<0?'negative':'positive');
      num.style.bottom=r.end+'%';
      column.append(bar,num);
    }
    b.append(column,el('span',r.year,'base-year'));
    cols.append(b);
  }
  plot.append(cols);
  const caption=el('figcaption');
  caption.append(el('span',t.yearNote));
  if(landing){
    const a=el('a',t.go(issuerName(state.id,lang),state.year));
    a.href=detailLink(state,lang);
    caption.append(a);
  }
  root.replaceChildren(label,legend,plot,caption);
}
