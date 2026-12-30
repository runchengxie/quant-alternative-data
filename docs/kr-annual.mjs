import {annual} from './kr-annual-data.mjs';

export const screens=['archive','strict','uniform'];
export const fields=['assets','profit','cash'];
export const selectedRule=params=>screens.includes(params.get('labels'))?params.get('labels'):'strict';
export const byYear=year=>annual.years.find(row=>row.year===year);

// Accounts can be usable in a forecast before a later label prevents scoring.
// Keep the number of such forecasts visible. Only scored years contribute to the gain.
export function outcomes(rule){
  const rows=annual[rule].filter(r=>r.year>=2019).map(r=>({
    year:r.year,formed:r.formed,scored:r.scored,gain:r.scored?r.base-r.direct:null
  }));
  const tests=rows.filter(r=>Number.isFinite(r.gain));
  const total=(data,key)=>data.reduce((sum,r)=>sum+r[key],0);
  return [...rows,{year:null,formed:total(rows,'formed'),scored:total(rows,'scored'),
    gain:tests.length?total(tests,'gain')/tests.length:null,tests:tests.length}];
}

export function support(year,field){
  const r=byYear(year);
  const n=r.fields[field].unsupported;
  if(!r.eligible)return 'empty';
  if(n===0)return 'line';
  return n===r.eligible?'file':'some';
}
