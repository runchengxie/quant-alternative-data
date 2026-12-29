import * as samples from './gross-results.mjs';

export const comparisons=['total','strict','unchanged','fixed','main'];

export function choose(params) {
  const key=params.get('test');
  return {test:comparisons.includes(key)?key:'total',
    sample:params.get('sample')==='development'?'development':'evaluation'};
}

export function sync(params,{test,sample}) {
  if(test==='total')params.delete('test');
  else params.set('test',test);
  if(sample==='evaluation')params.delete('sample');
  else params.set('sample',sample);
}

export function openStudy(state,lang) {
  const params=new URLSearchParams();
  sync(params,state);
  return 'gross-profit.html'+(params.size?'?'+params:'')+'#'+lang;
}

export function summary({test,sample}) {
  const dataset=samples[sample];
  return {dataset,selected:dataset.estimates[test]};
}

// Share a zero and a scale across groups, never mix rank points with level changes.
export function ticks() {
  const gains=Object.values(samples).flatMap(s=>comparisons.map(k=>Math.abs(s.estimates[k].gain)));
  const max=Math.max(...gains,.001);
  const base=10**Math.floor(Math.log10(max));
  return [1,1.5,2,3,4,5,6,8,10].find(v=>base*v>=max)*base;
}

export function limits(data) {
  let left=data.n;
  return ['java','assets','confirmation','currency','identity','listing','dates'].map(key=>{
    const excluded=data.exclusions[key];
    left-=excluded;
    return {key,excluded,left};
  });
}

export function number(lang,value,signed=false,digits=4) {
  const places=value!==0 && Math.abs(value)<10**-digits ? 6 : digits;
  return new Intl.NumberFormat(lang==='zh'?'zh-CN':'en-GB',{
    minimumFractionDigits:places,maximumFractionDigits:places,
    signDisplay:signed?'exceptZero':'auto'
  }).format(value);
}
