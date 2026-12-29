// Xiong'an New Power, 300152. Amounts are integer fen, from the group note
// on revenue and cost. The two group totals are also read from the income statement.
// Year, total revenue, total cost, principal revenue, cost, other revenue, cost.
export const rows=[
  [2023,20329631702,16843060881,19704366171,16430053303,625265531,413007578],
  [2024,19007331100,16976722669,18439800155,16865469398,567530945,111253271],
  [2025,24626725592,18828970726,23797331043,18132266488,829394549,696704238]
];
const assets=[78344942625,75617391729,67680378593];
export const versions=[
  {date:'2025-04-29',url:'https://static.cninfo.com.cn/finalpage/2025-04-29/1223390254.PDF',statement:81,note:154,balance:77,
    products:{2023:[20329631702,null],2024:[19007331100,null]}},
  {date:'2025-06-23',url:'https://static.cninfo.com.cn/finalpage/2025-06-23/1223953081.PDF',statement:81,note:155,balance:77,
    products:{2023:[19704366171,625265531],2024:[18439800155,567530945]}},
  {date:'2026-04-29',url:'https://static.cninfo.com.cn/finalpage/2026-04-29/1225251876.PDF',statement:82,note:153,balance:79,
    products:{2024:[18439800155,567530945],2025:[23797331043,829394549]}}
];
const correction='https://disc.static.szse.cn/disc/disk03/finalpage/2025-06-23/65b0ad27-59d6-4ef0-bac4-ef7d62bd4d58.PDF#page=1';
export const dates=versions.map(r=>r.date);

export function choose(params) {
  const at=params.get('at');
  const date=/^\d{4}-\d{2}-\d{2}$/.test(at)&&Number.isFinite(Date.parse(at))&&new Date(at).toISOString().slice(0,10)===at;
  const v=at===null?2:date?dates.findLastIndex(d=>d<=at):-1;
  const year=params.get('year')==='2023'?2023:params.get('year')==='2025'&&v===2?2025:2024;
  return {v,year};
}

export function jump(v,year,lang,basis='share') {
  const params=new URLSearchParams({at:dates[v],year});
  if(basis==='assets')params.set('basis',basis);
  return 'business-mix.html?'+params+'#'+lang;
}

function available(v,year) {
  // The last report covers FY2024 and FY2025. Use the most recent earlier
  // version for FY2023, never a future report.
  const source=year===2023&&v===2?1:v;
  if(!versions[v]||!Object.hasOwn(versions[source].products,year))throw new RangeError('No dated report');
  return source;
}

export function primary(v,year) {
  const index=available(v,year),doc=versions[index];
  const page=p=>doc.url+'#page='+p;
  return {index,note:page(doc.note),statement:page(doc.statement),product:page(15),balance:page(doc.balance),
    notice:v>0?correction:null};
}

function segment(revenue,cost,assets) {
  const profit=revenue-cost;
  return {revenue,cost,profit,margin:profit*100/revenue,ratio:profit*100/assets};
}

export function inspect(v,year) {
  const index=available(v,year);
  const [product,residual]=versions[index].products[year];
  const [,sales,cost,principal,direct,rest,otherCost]=rows.find(r=>r[0]===year);
  const balance=assets[year-2023];
  const total=segment(sales,cost,balance),main=segment(principal,direct,balance),other=segment(rest,otherCost,balance);
  if(principal+rest!==sales||direct+otherCost!==cost||product+(residual??0)!==sales)
    throw new RangeError('Inconsistent statement');
  return {year,total,main,other,assets:balance,product,residual,productShare:product*100/sales,
    salesShare:rest*100/sales,profitShare:other.profit*100/total.profit,gap:total.margin-main.margin};
}

export const visibleYears=v=>v<0?[]:v<2?[2023,2024]:[2023,2024,2025];

export function bridge(v,year) {
  if(year===2023)return null;
  // Use the two columns of one note. FY2025 only prints one of the two
  // figures needed for the FY2023 to FY2024 change.
  const source=year===2024?Math.min(v,1):v;
  const a=inspect(source,year-1),b=inspect(source,year);
  const change=key=>b[key].profit-a[key].profit;
  return {main:change('main'),other:change('other'),total:change('total')};
}
