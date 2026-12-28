import {cashAccounts} from './cash-accounts.mjs';
import {companies} from './rd-companies.mjs';

export const issuers={
  lenovo:companies.lenovo,tagen:['000090','Tagen Group','天健集团','Shenzhen Tianjian'],
  nintendo:companies.nintendo,txn:['TXN','Texas Instruments','德州仪器','Texas Instruments TI 德仪']
};
export const names=Object.keys(issuers);
export const issuerName=(id,lang)=>issuers[id][lang==='zh'?2:1];
export const annual=(id,year)=>cashAccounts.find(r=>r.id===id && Number(r.end.slice(0,4))===year);
export const dates=(id,changes=false)=>cashAccounts.filter(r=>r.id===id&&(!changes||r.change)).map(r=>+r.end.slice(0,4));
export const cashLink=(id,year,lang,changes=false)=>'cash.html?company='+id+'&year='+year+(changes?'&view=change':'')+'#'+lang;
export const companyYear={lenovo:2023,tagen:2025,nintendo:2025,txn:2024};
export function state(params) {
  const id=names.includes(params.get('company'))?params.get('company'):'lenovo';
  const y=Number(params.get('year'));
  const year=dates(id).includes(y)?y:companyYear[id];
  return {id,year,changes:params.get('view')==='change' && !!annual(id,year).change};
}

export function signedTotal(amounts){
  return amounts[1]+amounts[2]+amounts[3];
}

// One coordinate system per report. Show a total from zero, and each intervening step from the previous balance.
export function staircase(values) {
  const stop=values.length-1;
  let running=0;
  const data=values.map((value,i)=>{
    const total=i===0||i===stop;
    const start=total?0:running;
    const end=start+value;
    if(!Number.isSafeInteger(value)||!Number.isSafeInteger(end))throw Error('Unsafe cash flow amount');
    if(i===stop&&end!==running)throw Error('Inconsistent reconciliation');
    running=end;
    return {start,end,total,value};
  });
  const points=data.flatMap(d=>[d.start,d.end]);
  const min=Math.min(0,...points),max=Math.max(0,...points);
  const position=n=>min===max?50:(n-min)/(max-min)*100;
  return {zero:position(0),bars:data.map(d=>({...d,
    left:position(Math.min(d.start,d.end)),right:position(Math.max(d.start,d.end)),endAt:position(d.end)}))};
}

// The chart uses 100 million in Chinese and millions in English. The table retains the printed unit.
export function formatAmount(value,unit,lang,printed=false,signed=false){
  const scale=({CNY:100,USD_k:.001,USD_m:.000001,JPY_m:.000001})[unit];
  const divisor=printed?(unit==='CNY'?100:1):Math.round(scale*(lang==='zh'?1e8:1e6));
  const digits=printed?(unit==='CNY'?2:0):lang==='zh'?2:1;
  const n=Math.abs(value)/divisor;
  const fmt=new Intl.NumberFormat(lang==='zh'?'zh-CN':'en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
  const sign=value<0?'−':value>0&&signed?'+':'';
  return sign+fmt.format(n);
}

export function sourceUrl(row,page){
  return row.id==='txn'?row.document:row.document+'#page='+page;
}
export function pageList(row){
  return [...new Set(row.pages)].sort((a,b)=>a-b);
}
