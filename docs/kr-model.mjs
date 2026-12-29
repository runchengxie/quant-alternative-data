import {korea} from './kr-evidence.mjs';

export const modes=['name','code'];
export const years=korea.name.filter(r=>Number.isFinite(r.gain)).map(r=>r.year);
export const periods=[...years,null];
export const sum=(rows,key)=>rows.reduce((n,r)=>n+r[key],0);
export const mean=(rows,key)=>sum(rows,key)/rows.length;

export function view(query) {
  const year=years.find(y=>String(y)===query.get('year'))??null;
  return {year,match:query.get('match')==='code'?'code':'name'};
}

export function sync(query,{year,match}) {
  if(year===null)query.delete('year');else query.set('year',year);
  if(match==='code')query.set('match',match);else query.delete('match');
}

export const sample=state=>korea[state.match];
export const forecasts=state=>sample(state).filter(r=>years.includes(r.year));
export const intervals=['','flow_','versus_'];
const totals=['formed','available','scored','renamed','missing_outcome','same','different','missing'];
const metrics=['base','direct','extra',...intervals.flatMap(prefix=>['gain','lower','upper'].map(k=>prefix+k))];

export function summary(state) {
  const all=forecasts(state);
  if(state.year!==null)return all.find(r=>r.year===state.year);
  return Object.fromEntries([['year',null],
    ...totals.map(key=>[key,sum(all,key)]),...metrics.map(key=>[key,mean(all,key)])]);
}

export function bands(state) {
  const row=summary(state);
  return intervals.map(prefix=>({low:row[prefix+'lower'],high:row[prefix+'upper'],gain:row[prefix+'gain']}));
}

export function absence(state) {
  const row=summary(state);
  return [row.missing_outcome,state.match==='name'?row.renamed:0,row.available-row.scored];
}
