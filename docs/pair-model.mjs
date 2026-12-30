import {evidence} from './pair-data.mjs';

export const markets=['CN','US','KR'];
export const years=evidence.CN.rows.map(r=>r.year);
export const rules=['main','narrow','wide','any','large','positive','other','agree'];
export const ticks=[40,50,60,70];
export const position=x=>(x-40)*100/35;

export function reading(counts) {
  const [wins,losses,ties,cashAbsent,peerAbsent,both]=counts;
  const known=wins+losses+ties,missing=cashAbsent+peerAbsent+both,total=known+missing;
  const points=100*(wins+ties/2);
  return {wins,losses,ties,cashAbsent,peerAbsent,both,known,missing,total,
    rate:known?points/known:null,low:total?points/total:null,high:total?(points+missing*100)/total:null};
}

const sum=arr=>arr.reduce((a,b)=>a+b,0);
export function combineCounts(vectors) {
  const annual=vectors.map(reading);
  const combined=reading(vectors[0].map((_,i)=>sum(vectors.map(row=>row[i]))));
  // Totals describe the sample. Never let a bigger year change the weight of a rate.
  for(const name of ['rate','low','high']){
    combined[name]=annual.some(a=>a[name]===null)?null:sum(annual.map(a=>a[name]))/annual.length;
  }
  return {...combined,above:annual.filter(a=>a.low>50).length};
}
export function combine(rows,rule='main') {
  const combined=combineCounts(rows.map(r=>r[rule]));
  const column=rule==='narrow'?0:rule==='wide'?2:1;
  const eligible=sum(rows.map(r=>r.eligible)),pairs=sum(rows.map(r=>r.paired[column]));
  return {...combined,eligible,pairs,unpaired:eligible-2*pairs};
}
export function result(market,year,rule='main') {
  const rows=evidence[market].rows;
  return combine(year===null?rows:rows.filter(r=>r.year===year),rule);
}

// Follow-up after the first replay. These three rules share exactly the same matches.
// Subtract the nested counts within each year, never the published rates.
export function cashBands(market) {
  return [['any','main'],['main','large'],['large',null]].map(([include,exclude])=>{
    const groups=evidence[market].rows.map(row=>({
      ...row, band:row[include].map((n,i)=>n-(exclude?row[exclude][i]:0))
    }));
    return combine(groups,'band');
  });
}

export const scenario=(r,share)=>r.low===null?null:r.low+(r.high-r.low)*share/100;
export function balance(r) {
  return r.low!==null&&r.low<=50&&r.high>=50&&r.high>r.low?100*(50-r.low)/(r.high-r.low):null;
}
export function view(params,front=false) {
  const m=params.get('market'),y=params.get(front?'pairYear':'year'),s=params.get('assume');
  return {year:years.find(q=>String(q)===y)??null,market:markets.includes(m)?m:'CN',
    share:/^(100|[1-9]?[0-9])$/.test(s)?Number(s):0};
}
export const previousList=p=>p.get('story')==='selection'||p.has('listRule')||p.has('listYear');
export function sync(params,{market,year,share},front=false) {
  const key=front?'pairYear':'year';
  if(year===null)params.delete(key);
  else params.set(key,year);
  if(!front){
    params.set('market',market);
    if(share)params.set('assume',share);
    else params.delete('assume');
  }
  return params;
}
export function link(market,year,lang) {
  return 'profit-pairs.html?'+sync(new URLSearchParams(),{market,year})+'#'+lang;
}
export function format(lang) {
  const count=new Intl.NumberFormat(lang).format;
  const percent=new Intl.NumberFormat(lang,{maximumFractionDigits:1,minimumFractionDigits:1}).format;
  const rate=n=>n===null?'—':percent(n)+'%';
  const range=(a,b)=>a===b?rate(a):rate(a)+' – '+rate(b);
  return {count,rate,range};
}
