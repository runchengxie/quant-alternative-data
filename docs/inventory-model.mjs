import {inventory} from './inventory-data.mjs';
export {inventory};
export const firms=Object.keys(inventory);
export const years=[2019,2020,2021,2022,2023,2024];
export const bases=['all','closing','average'];

export function view(params) {
  const id=params.get('company'), year=Number(params.get('year')), basis=params.get('basis');
  return {id:firms.includes(id)?id:'advantest',year:years.includes(year)?year:2024,
    metric:params.get('metric')==='margin'?'margin':'sales',basis:bases.includes(basis)?basis:'all'};
}

export function sync(params,state) {
  params.set('company',state.id);
  params.set('year',state.year);
  for(const [key,def] of [['metric','sales'],['basis','all']]) {
    if(state[key]===def) params.delete(key);
    else params.set(key,state[key]);
  }
  return params;
}
export function detailLink(state,lang) {
  return 'inventory.html?'+sync(new URLSearchParams(),state)+'#'+lang;
}

export function windowFor(id,year) {
  const rows=inventory[id].rows, i=rows.findIndex(r=>r.reportYear===year);
  if(!years.includes(year)||i<1||i+1>=rows.length)throw new RangeError('Outside the study');
  return {previous:rows[i-1],row:rows[i],next:rows[i+1]};
}

export function category(r,basis) {
  if(r.phase!=='paired')return r.phase;
  if(basis==='all')return r.group;
  if(r.average_up===undefined)return 'unavailable';
  if(basis==='closing')return r.group;
  const up=r.group==='amount'||r.group==='both';
  return r.average_up?(up?'both':'days'):(up?'amount':'neither');
}

export function cohort(basis) {
  const rows= firms.flatMap(id=>years.map(year=>{
    const {row}=windowFor(id,year),group=category(row,basis);
    return {id,year,row,group,keep:group!=='policy'&&group!=='unavailable'};
  }));
  const kept=rows.filter(r=>r.keep);
  const stats=items=>({
    count:items.length,
    sold:items.filter(r=>r.row.growth>0).length,
    held:items.filter(r=>r.row.margin_change>=0).length,
    both:items.filter(r=>r.row.outcome==='both').length,
    fell:items.filter(r=>r.row.days_fell).length,
    joint:items.filter(r=>r.row.outcome==='both'&&r.row.days_fell).length
  });
  return {rows,build:stats(kept.filter(r=>r.group==='both')),
    others:stats(kept.filter(r=>r.group!=='both'))};
}

export function plotFor(id,metric) {
  // Fixed across issuers. Each bar refers to the fiscal close shown below it.
  const ticks=metric==='sales'?[-40,-20,0,20,40,60,80]:[-10,-5,0,5,10];
  const position=v=>100*(v-ticks[0])/(ticks.at(-1)-ticks[0]);
  const series=years.map(year=>{
    const {row}=windowFor(id,year);
    if(row.phase!=='paired')return {year,value:null};
    const value=metric==='sales'?row.growth:row.margin_change;
    return {year,value,group:row.group,bottom:position(Math.min(0,value)),
      height:Math.abs(position(value)-position(0)),end:position(value)};
  });
  return {ticks:ticks.map(value=>({value,bottom:position(value)})),series};
}

export function money(value,lang) {
  return new Intl.NumberFormat(lang==='zh'?'zh-CN':'en-US').format(value);
}

export function fmt(n,digits=1,signed=false) {
  const sign=signed&&n>0?'+':n<0?'−':'';
  return sign+Math.abs(n).toFixed(digits);
}

export function original(row,key) {
  return row.url+'#page='+row[key];
}
