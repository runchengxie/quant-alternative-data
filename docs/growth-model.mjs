import {results} from './rd-results.mjs';

export const markets=['CN','US'];
export const stages=['single','raw','industry','current','own','trend'];
export const mean=values=>values.length&&values.every(Number.isFinite)
  ?values.reduce((s,x)=>s+x,0)/values.length:null;
export function growthState(params) {
  const market=markets.includes(params.get('market'))?params.get('market'):'CN';
  const year=results[market].annual.find(r=>String(r.year)===params.get('year'))?.year??null;
  const stage=stages.includes(params.get('stage'))?params.get('stage'):'current';
  return {market,year,stage};
}
export function researchLink({market,year,stage},lang) {
  const params=new URLSearchParams({market});
  if(year) params.set('year',year);
  if(stage&&stage!=='current') params.set('stage',stage);
  return 'growth.html?'+params+'#'+lang;
}
export function salesLink({market,year,basis},lang) {
  const params=new URLSearchParams({market});
  if(year) params.set('year',year);
  if(basis==='own') params.set('basis','own');
  return 'sales.html?'+params+'#'+lang;
}
export function observations(market) {
  const {annual,summary}=results[market];
  const total=key=>annual.reduce((s,r)=>s+r.groups[key],0);
  const pooled={year:null,...summary,groups:{
    size:total('size'),high_missing:total('high_missing'),low_missing:total('low_missing'),
    high:mean(annual.map(r=>r.groups.high)),low:mean(annual.map(r=>r.groups.low))
  }};
  if(market==='CN') {
    pooled.full=mean(annual.map(r=>r.full));
    pooled.valuation=Object.fromEntries(['single','industry','current'].map(k=>
      [k,mean(annual.map(r=>r.valuation[k]))]));
  }
  return [...annual,pooled];
}
export function selected(market,year) {
  return observations(market).find(r=>r.year===year);
}
export function format(lang) {
  const locale=lang==='zh'?'zh-CN':'en-US';
  const value=opts=>{
    const formatter=new Intl.NumberFormat(locale,opts);
    return n=>Number.isFinite(n)?formatter.format(n).replace(/^-/, '−'):'—';
  };
  const digits=n=>({minimumFractionDigits:n,maximumFractionDigits:n});
  return {count:value({}),rate:value({style:'percent',...digits(2)}),
    points:value({...digits(2),signDisplay:'exceptZero'}),
    rank:value({...digits(3),signDisplay:'exceptZero'})};
}
export function slower(market) {
  return results[market].annual.filter(r=>r.groups.high!==null && r.groups.low!==null &&
    r.groups.high<r.groups.low).length;
}
export function growthScale() {
  const nums=markets.flatMap(m=>observations(m).flatMap(r=>[r.groups.low,r.groups.high])).filter(Number.isFinite);
  const min=Math.min(0,Math.floor(Math.min(...nums)*20)*5);
  const max=Math.max(5,Math.ceil(Math.max(...nums)*20)*5);
  const bottom=value=>100*(value-min)/(max-min);
  return {min,max,bottom,ticks:Array.from({length:1+(max-min)/5},(_,i)=>min+i*5)};
}
