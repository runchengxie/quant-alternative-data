import {observations} from './spread-data.mjs';
import {markets,years,format} from './pair-model.mjs';

export {markets,years};
export const cashFloors=[3,5,7];
export const levels=[1,5,10];
const unit=10000;
const sum=a=>a.reduce((t,n)=>t+n,0);
const ratio=(n,d)=>d?n/d:null;
const pct=(n,d)=>ratio(n*100,d);
const weighted=a=>a.some(x=>x===null)?null:ratio(sum(a),a.length);

export function view(params,home=false){
  const year=params.get(home?'lossYear':'year');
  return {market:markets.find(m=>m===params.get('market'))??'CN',
    year:years.find(y=>String(y)===year)??null,
    all:!home&&params.get('base')==='all'};
}

export const isPairs=p=>p.get('story')==='pairs'||p.has('pairYear');

export function sync(params,state,home=false){
  const key=home?'lossYear':'year';
  if(state.year===null)params.delete(key);
  else params.set(key,state.year);
  if(!home){
    params.set('market',state.market);
    if(state.all)params.set('base','all');
    else params.delete('base');
  }
  return params;
}

export function link(state,lang){
  return 'profit-spreads.html?'+sync(new URLSearchParams(),state)+'#'+lang;
}

// The two missing flags are distinct. Known losses on either side remain known.
export function losses(cells){
  const [both,highOnly,highLoss,peerOnly,neither,highSafe,peerLoss,peerSafe,absent]=cells;
  const total=sum(cells),known=both+highOnly+peerOnly+neither;
  const high=both+highOnly,peer=both+peerOnly;
  const highUnknown=peerLoss+peerSafe+absent;
  const peerUnknown=highLoss+highSafe+absent;
  const net=peer+peerLoss-high-highLoss;
  return {total,known,missing:total-known,high,peer,both,highOnly,peerOnly,neither,
    highUnknown,peerUnknown,absent,highConfirmed:high+highLoss,peerConfirmed:peer+peerLoss,
    cashRate:pct(high,known),peerRate:pct(peer,known),gap:pct(peer-high,known),
    low:pct(net-highUnknown,total),highEnd:pct(net+peerUnknown,total)};
}

export function contest([ahead,behind,close,missing]){
  const known=ahead+behind+close,total=known+missing,net=ahead-behind;
  return {ahead,behind,close,missing,known,total,win:pct(ahead,known),lose:pct(behind,known),
    gap:pct(net,known),low:pct(net-missing,total),highEnd:pct(net+missing,total)};
}

function pool(records,metrics){
  // Counts add. A large year has the same weight as a small one for rates and means.
  return Object.fromEntries(Object.keys(records[0]).map(k=>{
    const list=records.map(r=>r[k]);
    return [k,metrics.includes(k)?weighted(list):sum(list)];
  }));
}

export function switches(rows,all=false){
  return pool(rows.map(row=>losses(all?row.losses:row.profitable)),
    ['cashRate','peerRate','gap','low','highEnd']);
}

export function results(rows,floor=5,threshold=1){
  if(!cashFloors.includes(floor)||!levels.includes(threshold)||floor!==5&&threshold!==1)
    throw new RangeError('Unobserved comparison');
  return pool(rows.map(r=>{
    if(floor===3)return contest(r.smaller);
    if(floor===7)return contest(r.larger);
    const [a,b]=r.leads[levels.indexOf(threshold)],known=sum(r.main.slice(0,3));
    return contest([a,b,known-a-b,sum(r.main.slice(3))]);
  }),['win','lose','gap','low','highEnd']);
}

export function size(rows,cap=null){
  if(cap!==null&&!levels.includes(cap))throw new RangeError('Unobserved cap');
  return pool(rows.map(r=>{
    const known=sum(r.main.slice(0,3)),total=sum(r.main),absent=total-known;
    const earnings=r.totals[cap===null?0:levels.indexOf(cap)+1]/unit;
    const unbounded=cap===null&&absent>0;
    return {mean:ratio(earnings,known),median:r.median2===null?null:r.median2/(2*unit),
      low:unbounded?null:ratio(earnings-absent*(cap??0),total),
      highEnd:unbounded?null:ratio(earnings+absent*(cap??0),total)};
  }),['mean','median','low','highEnd']);
}

export function series(market,year=null){
  const rows=observations[market].rows;
  return year===null?rows:rows.filter(r=>r.year===year);
}

export function omissions(market){
  const rows=series(market);
  const each=rows.map((_,i)=>{
    const group=rows.filter((r,j)=>j!==i);
    return [results(group).gap,size(group).mean,size(group,5).mean];
  });
  const extrema=fn=>each[0].map((_,i)=>each.some(a=>a[i]===null)?null:fn(...each.map(a=>a[i])));
  return {issuer:observations[market].omit,year:{min:extrema(Math.min),max:extrema(Math.max)}};
}

export function labels(lang){
  const number=new Intl.NumberFormat(lang,{maximumFractionDigits:2,minimumFractionDigits:2}).format;
  const plain=x=>x===null?'—':number(Math.abs(x));
  const signed=x=>x===null?'—':(x<0?'−':x>0?'+':'')+plain(x);
  const interval=x=>{
    if(x.low===null||x.highEnd===null)return '—';
    const a=signed(x.low),b=signed(x.highEnd);
    if(x.low===x.highEnd)return a;
    return a===b?'≈'+a:a+' … '+b;
  };
  return {...format(lang),plain,signed,interval};
}
