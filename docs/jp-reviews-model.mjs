import {reviews} from './jp-reviews-data.mjs';

export const samples=reviews.filter(r=>r.forecasts.length);
export const years=samples.map(r=>r.year);
export const methods=['constant','shift','history','both','week'];
export const metrics=['precision','recall','loss','replaced'];
export const total=(rows,get)=>rows.reduce((n,r)=>n+get(r),0);
export const places=r=>Math.floor(r.eligible/10);

export function view(query) {
  return {year:years.find(y=>String(y)===query.get('year'))??2023,
    gap:query.get('gap')==='1'?1:0};
}

export function sync(query,{year,gap}) {
  query.set('year',year);
  if(gap)query.set('gap',1);
  else query.delete('gap');
  return query;
}

export function mean(gap=0,omit=null) {
  const rows=samples.filter(r=>r.year!==omit);
  return Object.fromEntries(methods.map(m=>[m,Object.fromEntries(metrics.map(k=>{
    const values=rows.map(r=>r.forecasts[gap].models[m][k]);
    return [k,values.every(Number.isFinite)?total(values,n=>n)/values.length:null];
  }))]));
}

export function difference(result){
  return result.both.precision-result.history.precision;
}

// Counts from the training years alone determine which group gets priority.
export function priority(year,gap){
  const earlier=reviews.filter(r=>r.year<year-gap);
  const rates=[false,true].map(prior=>{
    const side=(r,i)=>prior?r.counts.history[i]:(i?r.events:r.eligible)-r.counts.history[i];
    const n=total(earlier,r=>side(r,0)),hits=total(earlier,r=>side(r,1));
    return n?(hits+1)/(n+2):(1+total(earlier,r=>r.events))/(2+total(earlier,r=>r.eligible));
  });
  return {rates,order:Math.sign(rates[1]-rates[0])};
}

function choose(n,k){
  let c=1n;
  for(let i=1;i<=Math.min(k,n-k);i++)c=c*BigInt(n-i+1)/BigInt(i);
  return c;
}

// Select exactly 'take' reports from the tied block. Each subset is equally likely.
// Integer counting keeps both extremes even when the number of subsets is huge.
export function distribution(n,hits,take,first=0){
  if(![n,hits,take,first].every(v=>Number.isInteger(v)&&v>=0)||hits>n||take>n)
    throw new Error('Invalid review counts');
  const low=first+Math.max(0,take-(n-hits)),high=first+Math.min(hits,take);
  const weights=Array.from({length:high-low+1},(_,i)=>{
    const correct=i+low-first;
    return choose(hits,correct)*choose(n-hits,take-correct);
  });
  const scale=choose(n,take);
  if(weights.reduce((a,b)=>a+b,0n)!==scale)throw new Error('Incomplete outcomes');
  const prob=weights.map(w=>Number(w)/Number(scale));
  if(!prob.every(Number.isFinite))throw new Error('This archive needs a different numeric scale');
  const expected=first+(n?hits*take/n:0);
  return {low,high,expected,prob,take,n,hits,first};
}

export function ties(row,gap){
  const {rates,order}=priority(row.year,gap);
  const [n,events]=row.counts.history;
  const slots=places(row);
  const top=order>0?[n,events]:order<0?[row.eligible-n,row.events-events]:[row.eligible,row.events];
  const block=slots<=top[0]?distribution(...top,slots)
      :distribution(row.eligible-top[0],row.events-top[1],slots-top[0],top[1]);
  if(Math.abs(block.expected*100/slots-row.forecasts[gap].models.history.precision)>1e-8)
    throw new Error('Tied block does not reproduce the independent checks');
  return {...block,rates,order,slots};
}
