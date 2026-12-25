// Fictional nodes. A link always points from a supplier to its customer.
// A link is present on [start, end). T0, T1 and T2 are imaginary periods.
export const hubs = ['M','E','F','P'];
export const nodes = hubs.flatMap((prefix,group) =>
  Array.from({length:6}, (_,index) => ({id:prefix+index,group,index})));
const local = hubs.flatMap(prefix =>
  [1,2,3,4,5].map(i => [prefix+i,prefix+'0',i===4 ? 1 : 0,i===5 ? 2 : 3]));
const edges = [...local, ['M0','F0',0,3],['E0','F0',0,3],['F0','P0',0,3],
  ['M2','E0',1,3],['E3','P0',2,3],['M0','P1',0,1]];
export function active(step) {
  return edges.filter(([, ,start,end]) => start <= step && step < end);
}
export function adjacent(id,step) {
  return active(step).filter(([a,b]) => a===id || b===id)
    .map(([a,b]) => ({id:a===id ? b : a,upstream:b===id}));
}
