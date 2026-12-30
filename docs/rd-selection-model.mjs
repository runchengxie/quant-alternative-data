import {selection} from './rd-selection-data.mjs';

export const years=selection.map(r=>r.year),rules=['original','both'];
export const contrasts=['screen_free','matched_free','screen_matched'];
export const metrics=['pick_low','pick_high','rerank_low','rerank_high'];
export const errors=rule=>['all','read',rule,'outside_'+rule];
export const interval=(fmt,low,high)=>low===high?fmt.signed(low):fmt.range(low,high);

export function view(params,front=false) {
  const year=params.get(front?'listYear':'year');
  return {year:years.find(y=>String(y)===year)??years.at(-1),
          rule:params.get(front?'listRule':'rule')==='both'?'both':'original'};
}

export function sync(p,state,front=false) {
  p.set(front?'listYear':'year',state.year);
  p.set(front?'listRule':'rule',state.rule);
  return p;
}

export function detail(state,lang) {
  return 'rd-selection.html?'+sync(new URLSearchParams(),state)+'#'+lang;
}

export function isRankCover(params) {
  return params.get('story')==='ranks'||params.has('rankMarket')||params.has('rankYear');
}

export const changeCount=row=>Math.round(row.changed*row.slots/100);

export function yearData({rule,year}) {
  const panel=selection.find(d=>d.year===year);
  const m=panel.comparisons[rule],d=m.screen_free;
  const sh=[m.free_sh,m.screen_sh],count=changeCount(d);
  // Every displayed annual total is integral in this release. Never render
  // split ties from another sample as whole seats without checking first.
  if(!sh.every(n=>Number.isInteger(n)&&n>=0&&n<=d.slots)||Math.abs(d.changed*d.slots/100-count)>1e-7)
    throw new Error('Use a fractional representation for these weights');
  return {panel,m,d,count,sh,sz:sh.map(v=>d.slots-v),slots:d.slots};
}

export function means(rule,omit=null) {
  const periods=selection.filter(d=>d.year!==omit);
  const mean=xs=>xs.reduce((sum,v)=>sum+v,0)/xs.length;
  const lists=periods.map(d=>d.comparisons[rule]);
  const contrastsByName=Object.fromEntries(contrasts.map(k=>[k,Object.fromEntries(
    [...metrics,'changed'].map(metric=>[metric,mean(lists.map(d=>d[k][metric]))]))]));
  const gain=Object.fromEntries(errors(rule).map(k=>[k,mean(periods.map(d=>d.accuracy[k].gain))]));
  return {gain,...contrastsByName};
}
