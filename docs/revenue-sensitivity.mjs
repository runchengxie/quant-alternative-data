import {pairStudy} from './revenue-pairs.mjs';
import {continuations as review} from './revenue-continuations.mjs';
import {periods} from './revenue-periods.mjs';

export const size=values=>values.reduce((sum,value)=>sum+value,0);
export const passes=['first','joined','explicit','annual'];

// Keep the one multi-version issuer out of both extremes. These are arithmetic
// limits for a fixed set of file pairs, without assumptions about missing rows.
export function bounds([equal,rounded,changed]) {
  const total=pairStudy.single,read=equal+rounded+changed,unknown=total-read;
  if(unknown<0||read<=0)throw Error('Invalid pair total');
  return {read,unknown,observed:changed/read,low:changed/total,high:(changed+unknown)/total};
}

export function screens(params) {
  const choice=params.get('pages'),pass=passes.includes(choice)?choice:'first';
  const joined=pass!=='first',dated=params.get('record')==='dated';
  const version=dated?'dated':'baseline';
  const {original,inspected,remaining}=review;
  const additions=joined?[inspected,remaining]:[];
  if(pass==='explicit'||pass==='annual')additions.push(periods.years,periods.repeated);
  if(pass==='annual')additions.push(periods.relative);
  const stages={};
  for(const key of Object.keys(pairStudy.stages)) {
    const base=dated?original.dated[key]:pairStudy.stages[key];
    stages[key]=base.map((value,i)=>additions.reduce((sum,part)=>sum+part[version][key][i],value));
  }
  const seen=inspected.checked.numeric,unseen=remaining.checked.numeric;
  return {pass,joined,dated,stages,bounds:bounds(stages.numeric),added:size(seen)+size(unseen),different:seen[2]+unseen[2],
    seen:size(seen),seenChanges:seen[2],confirmed:size(original.checked.numeric)};
}

export const alternatives=passes.map(pass=>screens(new URLSearchParams({pages:pass})));
