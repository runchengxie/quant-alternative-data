import {growthState,mean} from './growth-model.mjs';
import {salesReview} from './sales-results.mjs';

export const bases=['latest','own'];
export const metrics=['history','current','stock','own'];
export function salesState(params) {
  const {market,year}=growthState(params);
  const basis=bases.includes(params.get('basis'))?params.get('basis'):'latest';
  return {market,year,basis};
}

const total=(rows,key)=>rows.every(r=>Number.isFinite(r[key]))?
  rows.reduce((sum,row)=>sum+row[key],0):null;
const average=(rows,key)=>mean(rows.map(r=>r[key]));
const correlations=['current','history','adjusted','alignment','controlled','own','own_controlled',
  'ps_current','ps_history','ps_controlled'];
const counts=['formed','n','size','low_overlap','high_overlap'];

// Keep the tests with a prior training window separate from the five descriptive years.
export function records(market) {
  const rows=salesReview[market], summary={year:null};
  for(const k of correlations) summary[k]=average(rows,k);
  for(const k of counts) summary[k]=total(rows,k);
  return [...rows,summary];
}
export function select(market,year) {
  return records(market).find(r=>r.year===year);
}
export function readings(row,basis) {
  return basis==='own'?[row.own,row.own_controlled]:[row.current,row.controlled];
}
export function chartScale() {
  const values=Object.keys(salesReview).flatMap(m=>records(m).flatMap(r=>bases.flatMap(b=>readings(r,b))));
  const max=Math.max(.1,Math.ceil(Math.max(...values.filter(Number.isFinite).map(Math.abs))*10)/10);
  const left=v=>Number.isFinite(v)?50+50*v/max:null;
  return {left,max};
}

export function forecastRows(market) {
  const rows=salesReview[market].filter(r=>r.year>=2022);
  const summary={year:null,n:total(rows,'n')};
  for(const key of metrics) summary['mae_'+key]=average(rows,'mae_'+key);
  return [...rows,summary];
}

export function modelComparison(row,basis) {
  const key=basis==='own'?'mae_own':'mae_stock';
  const change=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)?(a-b)*100:null;
  const [sales,current,combined]=[row.mae_history,row.mae_current,row[key]];
  return {
    errors:[sales,current,combined].map(v=>Number.isFinite(v)?100*v:null),
    currentGain:change(sales,current),historyGain:change(current,combined)
  };
}
