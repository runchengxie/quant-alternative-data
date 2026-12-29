import {japan} from './jp-evidence.mjs';

export const yearRows=japan.fiscal.filter(r=>r.year>2016);
export const years=yearRows.map(r=>r.year);
export const clockModes=['open','close'];
export const sum=(rows,key)=>rows.reduce((n,r)=>n+r[key],0);
export const scale=50*Math.ceil(Math.max(1,...yearRows.map(r=>r.march_only))/50);

export function view(query){
  return {year:years.find(y=>String(y)===query.get('year'))??2023,
    clock:query.get('clock')==='close'?'close':'open'};
}

export function sync(query,state){
  query.set('year',state.year);
  if(state.clock==='close')query.set('clock','close');
  else query.delete('clock');
}

export function deadline({year,clock}){
  const r=yearRows.find(v=>v.year===year);
  const weekday=new Date(Date.UTC(year,5,30)).getUTCDay();
  const weekend=[0,6].includes(weekday);
  const after=clock==='close'?r.after:r.after+r.pre_close;
  const close=year<2025?'15:00':'15:30';
  return {row:r,weekday,weekend,close,time:clock==='close'?close:'09:00',
    late:weekend?null:after,earlier:weekend?null:r.march_only-after};
}
