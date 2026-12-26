import {notes} from './network-notes.mjs';

export const fiscalYears=[2020,2021,2022,2023,2024,2025];

// Keep a named company across gaps. Falling back to another issuer would hide the gap.
export function selection(view,year,wanted) {
  const edges=view.active(year);
  const shown=new Set(edges.flatMap(([a,b])=>[a,b]));
  const selected=view.nodes.some(n=>n.id===wanted)?wanted:
    shown.has('tsmc')?'tsmc':(edges[0]??view.active(0)[0])[0];
  const sample=[...view.reports,...(view.contextOnly??[])].filter(r=>!year||r.year===year);
  return {edges,shown,selected,sample};
}

export function disclosures(sector) {
  const {reports,nodes,contextOnly=[]}=sector.view;
  const records=new Map();
  for (const row of [...reports,...contextOnly]) {
    const key=row.code+'-'+row.year;
    if(records.has(key)) throw Error('Multiple sources for '+key);
    const count=(row.customers??row.suppliers??[]).length;
    records.set(key,{row,count});
  }
  const codes=new Set(reports.map(r=>r.code));
  return nodes.filter(n=>codes.has(n.id)).map(issuer=>({
    sector,issuer,cells:fiscalYears.map(year=>records.get(issuer.id+'-'+year)??null)
  }));
}

export function caseSources(sector) {
  const note=notes[sector.id];
  const {issuer,cells}=disclosures(sector).find(item=>item.issuer.id===note.code);
  return {note,issuer,pages:note.years.map(year=>cells[fiscalYears.indexOf(year)].row)};
}

const el=id=>document.getElementById(id);
const make=(tag,text)=>{
  const node=document.createElement(tag);
  if(text!==undefined) node.textContent=text;
  return node;
};
const link=(row,text,label)=>{
  const a=make('a',text);
  a.href=row.url+'#page='+row.page;
  a.target='_blank';
  a.rel='noopener noreferrer';
  a.setAttribute('aria-label',label);
  a.title=label;
  return a;
};

export function ledger(catalog,sector,year,lang,t,choose) {
  const expanded=el('allIndustries').checked;
  const set=expanded?catalog:[sector];
  const head=make('tr');
  for(const label of [t.issuerColumn,...fiscalYears]) {
    const th=make('th',label);
    th.scope='col';
    head.append(th);
  }
  el('headings').replaceChildren(head);
  const page=r=>t.page+r.page+(lang==='zh'?' 页':'');
  const items=set.flatMap(disclosures);
  el('grid').replaceChildren(...items.map(({sector:s,issuer,cells})=>{
    const tr=make('tr'), th=make('th'), button=make('button',issuer[lang]);
    th.scope='row';
    button.type='button';
    button.title=s[lang]+' · '+issuer.id;
    button.onclick=()=>choose(s,issuer.id);
    button.append(make('span',issuer.id));
    th.append(button);
    tr.append(th);
    cells.forEach((data,i)=>{
      const td=make('td');
      if(fiscalYears[i]===year && s.id===sector.id) td.className='current';
      if(data) {
        const {row,count}=data;
        const tag=count?count+' '+t.edges:t.contextOnly;
        const label=[issuer[lang],row.year,tag,page(row)].join(' · ');
        const a=link(row,count||t.read,label);
        a.className=count?'evidence':'context';
        if(count) a.style.setProperty('--weight',Math.min(count/10,1)*78+8+'%');
        td.append(a);
      } else {
        const dash=make('span','—');
        dash.setAttribute('aria-label',t.missing);
        td.append(dash);
      }
      tr.append(td);
    });
    return tr;
  }));
  el('allLabel').textContent=t.showAll;
  el('ledgerTitle').textContent=t.ledger;
  el('ledgerNote').textContent=t.ledgerNote;
  const {issuer,note,pages}=caseSources(sector);
  el('caseRubric').textContent=issuer[lang]+'　/　'+issuer.id;
  el('caseTitle').textContent=note[lang][0];
  el('caseText').textContent=note[lang][1];
  el('caseLinks').replaceChildren(...pages.map(r=>{
    const label=[issuer[lang],r.year,page(r)].join(' · ');
    const a=link(r,String(r.year),label);
    a.append(make('span',page(r)+' ↗'));
    return a;
  }));
}
