import {filings} from './rd-cases.mjs';
import {annualFilings} from './rd-annual.mjs';

export const closeYear=r=>Number(r.end.slice(0,4));
export const maximum=Math.ceil(Math.max(...[filings,annualFilings].flatMap(source=>
  Object.values(source).flatMap(c=>c.rows.map(r=>r.intensity))))*20)/20;

export function views(id) {
  return id==='capcom'?['annual','admin','history']:['annual','history'];
}

function adminSeries(original) {
  const years=[];
  for(const r of original) {
    if(r.admin==null) continue;
    const {end,sales,published,reportYear,rdPage,salesPage,url}=r;
    const now={end,sales,published,reportYear,rdPage,salesPage,url,rd:r.admin,
      basis:'administration',intensity:r.admin/sales};
    const a=years.at(-1), b=years.at(-2);
    if(b&&closeYear(now)-closeYear(b)===2) {
      now.stock=(now.rd+.8*a.rd+.64*b.rd)/sales;
      now.own=now.intensity+.8*a.intensity+.64*b.intensity;
    }
    years.push(now);
  }
  return years;
}

// A missing period stays selectable. Changing the scope never substitutes a different year.
export function periods(id,view='annual') {
  const annual=annualFilings[id].rows, prior=filings[id].rows;
  const dates=[...new Set([...annual,...prior].map(r=>r.end))].sort();
  const use=view==='history'?prior:view==='admin'?adminSeries(annual):annual;
  return dates.map(end=>use.find(r=>r.end===end)??{end,missing:true});
}

export function caseState(params) {
  const id=params.get('company');
  const company=Object.hasOwn(filings,id)?id:'nintendo';
  const requested=params.get('view');
  const view=views(company).includes(requested)?requested:'annual';
  const rows=periods(company,view);
  const selected=rows.find(r=>r.end.slice(0,4)===params.get('year'))??rows.findLast(r=>!r.missing);
  const year=closeYear(selected);
  return view==='annual'?{company,year}:{company,year,view};
}

export function parts(prev,row) {
  if(!prev||!row||prev.missing||row.missing||prev.basis!==row.basis||closeYear(prev)+1!==closeYear(row))
    return null;
  const sameSales=row.rd/prev.sales, sameBudget=prev.rd/row.sales;
  const budgetFirst=row.change?.budgetFirst??[(sameSales-prev.intensity)*100,(row.intensity-sameSales)*100];
  const salesFirst=row.change?.salesFirst??[(row.intensity-sameBudget)*100,(sameBudget-prev.intensity)*100];
  const total=row.change?.total??(row.intensity-prev.intensity)*100;
  return {
    budget:budgetFirst[0], sales:budgetFirst[1], total, budgetFirst, salesFirst,
    reason:row.change?.reason,
    revenueChange:row.sales/prev.sales-1, expenseChange:prev.rd>0?row.rd/prev.rd-1:null
  };
}

// The outcome uses the next dated annual filing. A later table never supplies a missing outcome.
export function nextSales(id,r) {
  if(r.missing) return null;
  const records=annualFilings[id].rows;
  const i=records.findIndex(row=>row.end===r.end);
  if(i<0||!records[i+1]) return null;
  const next=records[i+1];
  return {year:closeYear(next),growth:next.sales/records[i].sales-1};
}

export function sourceUrl(row,page) {
  return row.url+(page?'#page='+page:'');
}
