import {comparisons} from './rank-evidence.mjs';

export const markets=['CN','US','KR'], models=['cash','gap'];
export const timings=['standard','delayed'];
const totals=['formed','scored','slots'];
const rates=['base','error','gain','error_low','error_high','changed','missing_in','missing_out',
  'pick_low','pick_high','middle','rerank_low','rerank_high'];

export function view(params,cover=false) {
  const market=params.get(cover?'rankMarket':'market');
  const period=params.get(cover?'rankYear':'year');
  const model=!cover&&params.get('model')==='gap'?'gap':'cash';
  const lag=!cover&&params.get('lag')==='1'?1:0;
  const year=period==='mean'?null:years({lag}).find(y=>String(y)===period)??2024;
  return {market:markets.includes(market)?market:'CN',year,model,lag};
}
export function sync(params,state,cover=false) {
  params.set(cover?'rankMarket':'market',state.market);
  params.set(cover?'rankYear':'year',state.year??'mean');
  if(!cover) {
    params.set('model',state.model);
    params.set('lag',state.lag);
  }
}
export function openStudy(state,lang) {
  const p=new URLSearchParams();
  sync(p,state);
  return 'profit-ranks.html?'+p+'#'+lang;
}
export function years({lag}) {
  return Array.from({length:6-lag},(_,i)=>2019+lag+i);
}
export function annual({market,model,lag},start=2019) {
  return comparisons.filter(r=>r.market===market&&r.model===model&&r.lag===lag&&r.year>=start);
}
function sum(rows,key) {
  return rows.reduce((n,r)=>n+r[key],0);
}
export function average(rows) {
  const result={year:null,n:rows.length};
  for(const k of totals)result[k]=sum(rows,k);
  for(const k of rates)result[k]=sum(rows,k)/rows.length;
  return result;
}
export function summary(state) {
  const rows=annual(state);
  return state.year===null?average(rows):rows.find(r=>r.year===state.year);
}
// Count each year once even if an industry or the observed sample gets larger.
export function influence(state) {
  const rows=annual(state);
  return rows.map(r=>({excluded:r.year,...average(rows.filter(x=>x!==r))}))
    .sort((a,b)=>a.rerank_low-b.rerank_low);
}
export function matched(state) {
  return timings.map((_,lag)=>average(annual({...state,lag},2020)));
}
// The common part cancels. Rescale within each year before taking a mean.
export function switched(state) {
  const rows=annual(state).filter(r=>state.year===null||r.year===state.year);
  if(!rows.length||rows.some(r=>r.changed<=0))return null;
  const endpoint=k=>rows.reduce((v,r)=>v+100*r[k]/r.changed,0)/rows.length;
  return [endpoint('rerank_low'),endpoint('rerank_high')];
}
// Fixed known percentiles. Shift unobserved added and removed weights symmetrically.
export function stress(row,shift) {
  if(!Number.isFinite(shift)||shift<0||shift>50)throw new RangeError('Shift outside 0–50');
  const mass=row.missing_in+row.missing_out;
  const threshold=row.middle>0&&row.pick_low<=0&&mass>0?Math.min(50,100*row.middle/mass):null;
  return {value:row.middle-mass*shift/100,threshold,mass};
}

export function format(lang) {
  const locale=lang==='zh'?'zh-CN':'en-US';
  const number=(n,d=3,sign=false)=>n.toLocaleString(locale,{minimumFractionDigits:d,
    maximumFractionDigits:d,signDisplay:sign?'exceptZero':'auto'}).replace('-','−');
  const signed=(n,d=3)=>number(n,n!==0&&Math.abs(n)<.5*10**-d?5:d,true);
  const range=(low,high,d=3)=>signed(low,d)+(lang==='zh'?' 至 ':' to ')+signed(high,d);
  const count=n=>number(n,0);
  return {number,signed,range,count};
}
