import {cashForecast} from './cash-results.mjs';
import {cashReplay} from './cash-replay.mjs';

export const contrast={split:['base','split'],total:['base','total'],extra:['total','split']};
export const years=cashForecast.CN.map(r=>r.year);
export function view(params){
  const market=params.get('market')!=='US'?'CN':params.get('sample')==='additional'?'replay':'US';
  const y=Number(params.get('year'));
  const id=params.get('test');
  return {market, year:years.includes(y)?y:null, test:Object.hasOwn(contrast,id)?id:'split',
          exclude:market==='replay'?params.get('exclude')!=='0':market==='US'&&params.get('exclude')==='1'};
}
export function studyLink({market,test,year,exclude},lang){
  const p=new URLSearchParams({market:market==='replay'?'US':market});
  if(market==='replay')p.set('sample','additional');
  if(year)p.set('year',year);
  if(test!=='split')p.set('test',test);
  if(market==='US'&&exclude)p.set('exclude','1');
  if(market==='replay'&&!exclude)p.set('exclude','0');
  return 'cash-forecast.html?'+p+'#'+lang;
}
export function tableFor({market,exclude}){
  if(market==='CN')return cashForecast.CN;
  return (market==='replay'?cashReplay:cashForecast)[exclude?'US_distinct':'US'];
}
export const historyFor=(rows,year)=>rows.filter(r=>r.year<=year-2&&r.paired>=30);
const sum=values=>values.reduce((a,b)=>a+b,0);
const mean=values=>sum(values)/values.length;
export function summary(rows){
  const tests=rows.filter(r=>r.base!=null);
  const avg=k=>mean(tests.map(r=>r[k]));
  return {year:null,count:tests.length,paired:sum(tests.map(r=>r.paired)),
    base:avg('base'),total:avg('total'),split:avg('split')};
}
function gain(r,key){
  const [from,to]=contrast[key];
  return (r[from]-r[to])*100;
}
export function stats(rows,key){
  const tests=rows.filter(r=>r.base!=null);
  const omissions=tests.map(row=>({year:row.year,mean:gain(summary(tests.filter(r=>r!==row)),key)}));
  const values=omissions.map(v=>v.mean);
  return {gain:gain(summary(tests),key),wins:tests.filter(r=>gain(r,key)>0).length,n:tests.length,
    omissions,low:Math.min(...values),high:Math.max(...values)};
}
// Keep the same scale across markets, years and all three contrasts.
const max=Math.max(...[...Object.values(cashForecast),...Object.values(cashReplay)].flatMap(rows=>rows.filter(r=>r.base!=null)
  .flatMap(r=>Object.keys(contrast).map(k=>Math.abs(gain(r,k))))));
export const boundary=Math.ceil(max*5)/5;
export function span(row,key){
  if(row.base==null)return null;
  const pp=gain(row,key);
  const x=50+pp*50/boundary;
  return {pp,left:Math.min(50,x),right:Math.max(50,x)};
}
