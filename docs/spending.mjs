import {topic} from './library.mjs';
import {annual,cashLink} from './cash-model.mjs';
import {companies,issuerName,caseLink,reportsLink,manufacturers,inventoryLink} from './rd-companies.mjs';
import {filings} from './rd-cases.mjs';
import {annualFilings} from './rd-annual.mjs';
import {el,choices} from './growth-plot.mjs';
import {format} from './growth-model.mjs';
import {caseState,closeYear,maximum,nextSales,parts,periods,sourceUrl,views} from './spending-model.mjs';
import {text} from './spending-copy.mjs';

const $=id=>document.getElementById(id);
const state={view:'annual',...caseState(new URLSearchParams(location.search))};
let order='budgetFirst';
let lang,t,fmt,day;

function link(label,href) {
  const a=el('a',label);
  a.href=href;
  return a;
}
function example(company,year,view,caption) {
  return link(caption??t.select(issuerName(company,lang),year),caseLink(company,lang,year,view));
}
function source(r,field,caption) {
  const page=r[field];
  return link(caption+' · '+(page?t.page(page):t.table)+' ↗',sourceUrl(r,page));
}
function citation(r) {
  return t.report(r.reportYear,r.published?day.format(new Date(r.published)):null);
}
function references(r) {
  const ir=reportsLink(state.company,lang);
  const same=r.salesPage===r.rdPage;
  if(!ir) return same?[source(r,'rdPage',t.file)]:
    [source(r,'salesPage',t.revenueFile),source(r,'rdPage',t.expenseFile)];
  // Identify the exact archived edition, but send the reader to the issuer’s own library.
  const doc=r.document??new URL(r.url).pathname.split('/').pop();
  const labels=[t.exchange,doc,doc.toLowerCase().endsWith('_c.pdf')?t.chinese:t.english];
  if(same) labels.push(t.page(r.rdPage));
  else labels.push(t.revenueFile+' '+t.page(r.salesPage),t.expenseFile+' '+t.page(r.rdPage));
  return [link(t.reports+' ↗',ir),el('span',labels.join(' · ')),el('span',t.sourceNote)];
}
function focusChoice(id) {
  $(id).querySelector('[aria-pressed=true]').focus({preventScroll:true});
}
function pick() {
  $('selector').replaceChildren(...['JP','HK'].map(region=>{
    const area=el('div'), names=Object.keys(companies).filter(id=>annualFilings[id].market===region);
    area.append(el('h3',t[region]),choices(names.map(id=>[id,issuerName(id,lang)]),state.company,
      t.switcher+' · '+t[region],name=>{
        state.company=name;
        if(!views(name).includes(state.view)) state.view='annual';
        const rows=periods(name,state.view);
        if(!rows.some(r=>closeYear(r)===state.year)) state.year=closeYear(rows[0]);
        show();
        focusChoice('selector');
      }));
    return area;
  }));
  const modes=views(state.company).map(v=>[v,t[v==='annual'&&state.company==='capcom'?'group':v]]);
  $('mode').replaceChildren(choices(modes,state.view,t.choose,v=>{
    state.view=v;
    show();
    focusChoice('mode');
  }));
}

function yearChart(rows) {
  const select=i=>{
    state.year=closeYear(rows[i]);
    show();
    $('annual').children[i].focus({preventScroll:true});
  };
  $('annual').replaceChildren(...rows.map((r,i)=>{
    const year=closeYear(r), value=fmt.rate(r.intensity);
    const b=el('button'),bar=el('span');
    b.type='button';
    b.setAttribute('aria-label',year+' · '+(r.missing?t.missing:t.basis[r.basis]+' · '+value));
    b.setAttribute('aria-pressed',String(year===state.year));
    if(r.previous) b.className='seam';
    if(r.missing) b.className='missing';
    else {
      const mark=el('i');
      mark.style.width=100*r.intensity/maximum+'%';
      bar.append(mark);
    }
    b.append(String(year),bar,el('b',value));
    b.onclick=()=>select(i);
    b.onkeydown=e=>{
      const j={ArrowUp:i-1,ArrowDown:i+1,Home:0,End:rows.length-1}[e.key];
      if(j===undefined) return;
      e.preventDefault();
      if(rows[j]) select(j);
    };
    return b;
  }));
}

function move(key,value,limit) {
  const row=el('div',undefined,'movement '+key);
  const track=el('span'),mark=el('i');
  track.setAttribute('aria-hidden','true');
  mark.style.width=50*Math.abs(value)/limit+'%';
  mark.style[value<0?'right':'left']='50%';
  track.append(mark);
  row.append(el('div',t[key]),track,el('b',fmt.rank(value)));
  return row;
}
function attribute(r,split) {
  $('attribution').hidden=!split;
  if(!split) {
    for(const key of ['rates','drivers','order','interpretation','arithmetic']) $(key).replaceChildren();
    return;
  }
  const {year}=state;
  $('drivers').textContent=t.drivers(year-1,year);
  $('order').replaceChildren(choices(['budgetFirst','salesFirst'].map(id=>[id,t[id]]),order,t.order,id=>{
    order=id;
    attribute(r,split);
    focusChoice('order');
  }));
  const limit=Math.max(.001,...[split.total,...split.budgetFirst,...split.salesFirst].map(Math.abs));
  const [rd,sales]=split[order];
  $('rates').replaceChildren(move('rd',rd,limit),move('sales',sales,limit),move('total',split.total,limit));
  $('arithmetic').textContent=t.steps[order]+' '+t.rounding;
  const detail=$('interpretation');
  detail.replaceChildren(el('div',t.reason[split.reason]??t.alternate));
  outcome(detail,r);
}
function outcome(detail,r) {
  const {company,year}=state;
  const next=nextSales(company,r);
  if(next) {
    detail.append(example(company,next.year,'annual',t.following(next.year)+'   '+fmt.rate(next.growth)+' →'),
      el('p',t.lookback));
  } else detail.append(el('p',year===2025?t.final:t.unavailable));
}
function unavailable(r) {
  const {company,year,view}=state;
  const note=company==='netease'?t.prelisting:view==='admin'?t.missingAdmin:t.missingHistory;
  $('answer').textContent=issuerName(company,lang)+' · '+year+'　'+note;
  $('figures').replaceChildren(el('h3',t.year(day.format(new Date(r.end)))),el('p',t.missing),
    example(company,year,view==='annual'?'history':'annual',t.openOther));
  $('case-note').textContent=note;
  $('case-sources').replaceChildren();
  $('rule').textContent=t.tooShort;
}
function show() {
  const {company,year,view}=state;
  const {ticker,market,unit}=annualFilings[company];
  const rows=periods(company,view), index=rows.findIndex(r=>closeYear(r)===year);
  const r=rows[index], prev=rows[index-1], split=parts(prev,r);
  const name=issuerName(company,lang);
  document.title=name+' · '+t.title+' · Filing Atlas';
  $('research').textContent=name+' · '+year+'　'+t.research;
  $('issuer').textContent=name;
  $('code').textContent=t.name(t[market],ticker);
  $('scope').textContent=t.scope+(view==='history'&&company==='capcom'?' '+t.seam:'');
  history.replaceState(null,'',caseLink(company,lang,year,view));
  pick();
  yearChart(rows);
  attribute(r,split);
  if(r.missing) return unavailable(r);

  const date=day.format(new Date(r.end));
  const headline=split?t.change(fmt.rate(split.expenseChange),fmt.rate(split.revenueChange)):
    prev&&!prev.missing?t.gap:t.first;
  const extra=split?.reason==='sales'?' '+(split.expenseChange<0?t.shrinking:t.slump):'';
  $('answer').textContent=t.lead(name,date,fmt.rate(r.intensity))+' '+headline+extra;
  const info=el('dl');
  const entries=[['sales',fmt.count(r.sales)],['rd',fmt.count(r.rd)],['share',fmt.rate(r.intensity)]];
  if(split) entries.push(['salesChange',fmt.rate(split.revenueChange)],['rdChange',fmt.rate(split.expenseChange)]);
  for(const [key,value] of entries) info.append(el('dt',t[key]),el('dd',value));
  $('figures').replaceChildren(el('h3',t.year(date)),el('div',t.rates+' · '+t.units[unit]),info,
    el('p',t.basis[r.basis]),el('p',citation(r)));
  if(year<r.reportYear) $('figures').append(el('p',t.later,'later'));
  if(!split) outcome($('figures'),r);
  $('case-note').textContent=view==='history'?
    (company==='netease'&&year<2020?t.prelisting:t.archive):t.companyNote[company];
  $('case-sources').replaceChildren(...references(r));
  if(manufacturers.includes(company))$('case-sources').append(
    link(topic('inventory',lang).name+' →',inventoryLink(company,lang,year)));
  if(annual(company,year)) $('case-sources').append(link(topic('cashCases',lang).name+' →',cashLink(company,year,lang)));
  $('rule').textContent=t.weight+' '+(r.stock!=null?t.reading(fmt.rate(r.stock),fmt.rate(r.own)):t.tooShort);
}

function pairedYears() {
  const rows=annualFilings.lenovo.rows;
  const table=el('table'),header=table.createTHead().insertRow();

  const heading=el('th',t.columns[0]);
  heading.scope='col';
  header.append(heading);
  const body=table.createTBody();
  const metrics=t.columns.slice(1).map(label=>{
    const tr=body.insertRow(), metric=el('th',label);
    metric.scope='row';
    tr.append(metric);
    return tr;
  });
  for(const year of [2023,2024]) {
    const title=el('th');
    title.scope='col';
    title.append(example('lenovo',year,'annual',year+' →'));
    header.append(title);
    const i=rows.findIndex(r=>closeYear(r)===year), r=rows[i];
    const result=parts(rows[i-1],r), next=nextSales('lenovo',r);
    metrics[0].insertCell().textContent=fmt.rate(result.expenseChange);
    metrics[1].insertCell().textContent=fmt.rate(result.revenueChange);
    metrics[2].insertCell().textContent=fmt.rank(result.total);
    metrics[3].insertCell().append(el('span',next.year),fmt.rate(next.growth));
  }
  table.setAttribute('aria-labelledby','pair');
  $('lenovo').replaceChildren(table);
  $('examples').replaceChildren(example('capcom',2020),example('nintendo',2025),example('electron',2024));
}

function versions() {
  const comparison=filings.capcom.rows.find(r=>r.previous);
  const group=annualFilings.capcom.rows.find(r=>closeYear(r)===2022);
  const items=[[comparison.previous,t.original],[group,t.investment],[comparison,t.newest]];
  $('versions').replaceChildren(...items.map(([r,caption])=>{
    const block=el('div');
    block.append(el('h3',caption),el('b',fmt.count(r.rd),'difference'),
      el('span',t.comparison(t.units.JPY_m,fmt.rate(r.rd/r.sales))),
      el('p',t.basis[r.basis]),source(r,'rdPage',citation(r)));
    return block;
  }));
  $('scopes').replaceChildren(...views('capcom').map(v=>example('capcom',2022,v,
    t[v==='annual'?'group':v]+' →')));
}
function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=text[lang];
  fmt=format(lang);
  day=new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',{dateStyle:'long',timeZone:'UTC'});
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['rubric','title','ratio','pair','puzzle','lesson','compare','recast','counting','caveats']) {
    $(key).textContent=t[key];
  }
  if(t.titleParts) $('title').replaceChildren(...t.titleParts.map(s=>el('span',s)));
  show();
  pairedYears();
  versions();
  const related=key=>link(topic(key,lang).name+(topic(key,lang).external?' ↗':' →'),topic(key,lang).href);
  $('references').replaceChildren(example('capcom',2022,'annual',t.openCap),related('rdMethods'));
  document.querySelector('.pages').replaceChildren(...['investing','cash','reading','overview'].map(related));
}
window.addEventListener('hashchange',render);
render();
