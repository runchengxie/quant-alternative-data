import {coverage} from './rd-screen-data.mjs';

export const years=Array.from({length:10},(_,i)=>2016+i);
export const markets=['SZ','SH'];
export const rules=['expense','heading','hit','extended'];
export const boards=['00','30','60','68'];

export const counts=([read,expense,heading,hit,extended])=>({read,expense,heading,hit,extended});
export function panel(market,span,registered=false){
  const [codes,always,both,gain,loss,start,end]=coverage.panels[market][span+(registered?'_registration':'')];
  return {codes,always,both,gain,loss,start,end};
}

export function annual(market,year){
  const report=coverage.annual[market].find(([y])=>y===year);
  return report?counts(report.slice(1)):null;
}

export function recent(market){
  return coverage.annual[market].filter(([year])=>year>=2021)
    .reduce((a,r)=>Object.fromEntries(Object.entries(counts(r.slice(1))).map(([k,v])=>[k,a[k]+v])),
      counts([0,0,0,0,0]));
}

export function view(query){
  const raw=query.get('year'),rule=query.get('rule');
  return {year:years.find(y=>String(y)===raw)??2024,rule:rules.includes(rule)?rule:'hit'};
}

export function sync(query,{year,rule}){
  if(year===2024)query.delete('year');else query.set('year',String(year));
  if(rule==='hit')query.delete('rule');else query.set('rule',rule);
}

export function chartRow(year,rule){
  return markets.map(market=>{
    const r=annual(market,year);
    if(!r?.read)return {read:0,found:null,share:null};
    return {read:r.read,found:r[rule],share:r[rule]/r.read};
  });
}
