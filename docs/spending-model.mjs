import {filings} from './rd-cases.mjs';

export function caseState(params) {
  const name=params.get('company');
  const company=Object.hasOwn(filings,name)?name:'nintendo';
  const rows=filings[company].rows;
  const year=Number((rows.find(r=>r.end.slice(0,4)===params.get('year'))??rows.at(-1)).end.slice(0,4));
  return {company,year};
}

export function parts(prev,row) {
  if(!prev||prev.basis!==row.basis) return null;
  // Start at last year's sales. Attribute the interaction to the denominator, explicitly.
  const sameSales=row.rd/prev.sales;
  return {
    budget:(sameSales-prev.intensity)*100, sales:(row.intensity-sameSales)*100,
    total:(row.intensity-prev.intensity)*100,
    revenueChange:row.sales/prev.sales-1, expenseChange:prev.rd>0?row.rd/prev.rd-1:null
  };
}
export function sourceUrl(row,page) {
  return row.url+(page?'#page='+page:'');
}
