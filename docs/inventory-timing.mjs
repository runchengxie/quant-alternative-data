import {inventoryResults} from './inventory-results.mjs';
import {inventory,money,original} from './inventory-model.mjs';
import {el} from './growth-plot.mjs';
import {issuerName} from './rd-companies.mjs';

export const ticks=[0,30,60,90,120];
export function intervals(id) {
  // Use calendar dates throughout, independent of the browser's time zone and daylight saving.
  const offset=(end,d)=>(Date.parse(d)-Date.parse(end))/86400000;
  return inventoryResults[id].rows.map((row,i)=>{
    const report=inventory[id].rows[i];
    const start=offset(row.end,row.dated),stop=offset(row.end,row.published);
    if(report.end!==row.end||row.published!==report.published||row.lead!==stop-start||
       start<=0||stop<=start||stop>ticks.at(-1))throw new RangeError('Check the inventory timeline');
    return {year:report.reportYear,row,report,start,stop};
  });
}

export function endpoint(value) {
  return value==='2018'||value==='2025'?Number(value):null;
}

function link(text,href) {
  const a=el('a',text);
  a.href=href;
  return a;
}

function detail(target,id,selection,lang,t) {
  const {year,row,report}=selection;
  const dates=el('dl');
  const pair=(label,value)=>{
    const dd=el('dd');
    dd.append(value);
    dates.append(el('dt',label),dd);
  };
  pair(t.close,row.end);
  pair(t.results,link(row.dated+' ↗',original(row,'datePage')));
  pair(t.annual,row.published);
  const title=issuerName(id,lang)+' · '+t.base(year);
  const lines=el('table');
  const head=el('tr');
  for(const heading of [t.unit[inventory[id].unit],t.resultsPdf,t.annualPdf]){
    const cell=el('th',heading);
    cell.scope='col';
    head.append(cell);
  }
  const header=el('thead'),body=el('tbody');
  header.append(head);
  lines.append(header,body);
  lines.setAttribute('aria-label',title);
  for(const [key,label,page] of [['sales',t.revenue,'incomePage'],['cost',t.cost,'incomePage'],['stock',t.stock,'inventoryPage']]){
    const tr=el('tr'),th=el('th',label);
    th.scope='row';
    tr.append(th);
    for(const [index,document] of [row,report].entries()){
      const td=el('td'),value=money(document[key],lang);
      const a=link(value,original(document,page));
      const description=[title,index?t.annualPdf:t.resultsPdf,label,value,t.page(document[page])].join(' · ');
      a.title=description;
      a.setAttribute('aria-label',description);
      td.append(a);
      tr.append(td);
    }
    body.append(tr);
  }
  target.replaceChildren(el('h3',title),dates,lines);
  const reason=row.group?t.statement(t.groups[row.group]):t.endpoints;
  target.append(el('p',(row.match?t.same:t.diff)+' '+reason));
  if(row.phase==='policy')target.append(el('p',row.policyPage?t.unscored:t.laterChange));
  if(row.policyPage){
    const links=el('div',undefined,'sources');
    links.append(link(t.resultsPdf+' · '+t.page(row.policyPage),original(row,'policyPage')),
      link(t.annualPdf+' · '+t.page(report.note.page),report.url+'#page='+report.note.page));
    target.append(el('p',t.policyPages[id]),links);
  }
  if(id==='electron')target.append(el('p',t.translation),
    link(t.japaneseDates,'https://www.tel.co.jp/ir/library/report/'));
}

export function drawTiming(chart,panel,id,selectedYear,lang,t,select) {
  const rows=intervals(id);
  const axis=el('div',undefined,'interval');
  const scale=el('span',undefined,'timing-ticks');
  const pct=d=>100*d/ticks.at(-1)+'%';
  for(const tick of ticks){
    const label=el('span',tick);
    label.style.left=pct(tick);
    scale.append(label);
  }
  axis.append(el('span',t.period),scale,el('span',t.gap));
  chart.replaceChildren(axis);
  for(const {year,row,start,stop} of rows){
    const button=el('button',undefined,'interval');
    button.dataset.year=year;
    button.setAttribute('aria-pressed',String(year===selectedYear));
    const description=[t.base(year),t.results+' '+row.dated,t.annual+' '+row.published,t.daysApart(row.lead)].join(' · ');
    button.title=description;
    button.setAttribute('aria-label',description);
    const track=el('span',undefined,'interval-track'),mark=el('i');
    mark.style.left=pct(start);
    mark.style.width=pct(stop-start);
    track.append(mark);
    button.append(el('span',year),track,el('span',t.daysApart(row.lead)));
    button.onclick=()=>select(year);
    chart.append(button);
  }
  detail(panel,id,rows.find(r=>r.year===selectedYear),lang,t);
}
