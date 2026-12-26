import {notices} from './exit-notices.mjs';
export {notices};

export const oldCode=r=>r.symbol.slice(0,6);
export const noticeLink=(r,lang)=>'exits.html?notice='+oldCode(r)+'#'+lang;
export const terms=r=>[oldCode(r),r.issuer,r.symbol,r.board_code,r.successor].filter(Boolean);

export function lookup(code) {
  if(!code) return;
  return notices.find(r=>r.symbol===code || oldCode(r)===code || r.board_code===code);
}

export function matches(query,kind='') {
  const parts=query.normalize('NFKC').toUpperCase().trim().split(/\s+/);
  return notices.filter(r=>(!kind || r.form===kind) &&
    parts.every(q=>[...terms(r),r.delisted.slice(0,4)].some(x=>x.toUpperCase().includes(q))));
}
