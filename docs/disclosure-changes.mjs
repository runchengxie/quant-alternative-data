// Compare the same reporting issuer and direction, never interpolate missing years.
export function compare(view,year) {
  if (!year) return null;
  const prior=view.active(year-1);
  if (!prior.length) return null;
  const current=view.active(year);
  const keyed=edges=>new Map(edges.map(([a,b,refs])=>[a+'>'+b,refs]));
  const before=keyed(prior), now=keyed(current), all=keyed(view.active(0));
  const covered=(refs,y)=>refs.some(r=>view.reports.some(s=>s.year===y && s.code===r.code));
  const same=(refs,others)=>others?.some(r=>refs.some(s=>s.code===r.code));
  const status=new Map();
  for (const [key,refs] of now) {
    let kind='first';
    if (same(refs,before.get(key))) kind='continued';
    else if (!covered(refs,year-1) || before.has(key)) kind='unpaired';
    else if (all.get(key).some(r=>r.year<year-1)) kind='returned';
    status.set(key,kind);
  }
  const absent=[];
  for (const [a,b,refs] of prior) {
    if (now.has(a+'>'+b)) continue;
    const context=refs.some(r=>view.contextOnly?.some(s=>s.year===year && s.code===r.code));
    absent.push({a,b,refs,kind:covered(refs,year)?'unlisted':context?'notPlotted':'missingReport'});
  }
  return {status,absent};
}
