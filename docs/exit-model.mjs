import {dates} from './exit-counts.mjs';
export {dates};
export const horizons=[1,5,20,60,120,252];

export function select(day, sessions) {
  const row=dates.find(d=>String(d[0])===String(day));
  const values=row??dates.reduce((t,d)=>t.map((n,i)=>n+d[i]),Array(10).fill(0));
  const causes=values.slice(1,4);
  const total=causes.reduce((a,b)=>a+b,0);
  const series=values.slice(4);
  const index=horizons.includes(Number(sessions))?horizons.indexOf(Number(sessions)):2;
  return {day:row?.[0]??0,total,causes,series,index,n:horizons[index],found:series[index]};
}
