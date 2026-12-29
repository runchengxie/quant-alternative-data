import {pairStudy} from './revenue-pairs.mjs';
import {continuations as review} from './revenue-continuations.mjs';

export const size=values=>values.reduce((sum,value)=>sum+value,0);

export function screens(params) {
  const joined=params.get('pages')==='joined',dated=params.get('record')==='dated';
  const version=dated?'dated':'baseline';
  const {original,inspected,remaining}=review;
  const stages={};
  for(const key of Object.keys(pairStudy.stages)) {
    const base=dated?original.dated[key]:pairStudy.stages[key];
    stages[key]=base.map((value,i)=>joined?value+inspected[version][key][i]+remaining[version][key][i]:value);
  }
  const seen=inspected.checked.numeric,unseen=remaining.checked.numeric;
  return {joined,dated,stages,added:size(seen)+size(unseen),different:seen[2]+unseen[2],
    seen:size(seen),seenChanges:seen[2],confirmed:size(original.checked.numeric)};
}
