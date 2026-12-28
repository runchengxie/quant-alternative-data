import {topic} from './library.mjs';
import {companies, issuerName, caseLink} from './rd-companies.mjs';
import {filings} from './rd-cases.mjs';
import {el, choices} from './growth-plot.mjs';
import {format} from './growth-model.mjs';
import {caseState,parts,sourceUrl} from './spending-model.mjs';
import {text} from './spending-copy.mjs';

const $=id=>document.getElementById(id);
const state=caseState(new URLSearchParams(location.search));
const maximum=Math.ceil(Math.max(...Object.values(filings).flatMap(c=>c.rows.map(r=>r.intensity)))*20)/20;
let lang, t, fmt, day;

function link(label,href) {
  const a=el('a',label);
  a.href=href;
  return a;
}
function source(r,field,caption) {
  const page=r[field];
  return link(caption+' · '+(page?t.page(page):t.table)+' ↗',sourceUrl(r,page));
}
function citation(r) {
  return t.report(r.reportYear,r.published?day.format(new Date(r.published)):null);
}
function pick() {
  $('selector').replaceChildren(...['JP','HK'].map(region=>{
    const area=el('div'), names=Object.keys(companies).filter(id=>filings[id].market===region);
    area.append(el('h3',t[region]),choices(names.map(id=>[id,issuerName(id,lang)]),state.company,
      t.switcher+' · '+t[region],name=>{
        state.company=name;
        show();
        document.querySelector('#selector [aria-pressed=true]').focus({preventScroll:true});
      }));
    return area;
  }));
}
function yearChart(rows) {
  const select=i=>{
    state.year=Number(rows[i].end.slice(0,4));
    show();
    $('annual').children[i].focus({preventScroll:true});
  };
  $('annual').replaceChildren(...rows.map((r,i)=>{
    const year=Number(r.end.slice(0,4)), value=fmt.rate(r.intensity);
    const b=el('button'),bar=el('span'),mark=el('i');
    b.type='button';
    b.setAttribute('aria-label',year+' · '+t.basis[r.basis]+' · '+value);
    b.setAttribute('aria-pressed',String(year===state.year));
    if(r.previous) b.className='seam';
    mark.style.width=100*r.intensity/maximum+'%';
    bar.append(mark);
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
function show() {
  const {company,year}=state;
  const {rows,ticker,market,unit}=filings[company];
  const index=rows.findIndex(r=>Number(r.end.slice(0,4))===year);
  const r=rows[index], prev=rows[index-1], split=parts(prev,r);
  const name=issuerName(company,lang);
  document.title=name+' · '+t.title+' · Filing Atlas';
  $('issuer').textContent=name;
  $('answer').textContent=company==='nintendo'&&year===2025?t.answer:
    t.lead(name,day.format(new Date(r.end)),fmt.rate(r.intensity))+' '+
    (r.previous?t.version(fmt.rate(r.previous.rd/r.previous.sales)):
      split?t.change(fmt.rate(split.expenseChange),fmt.rate(split.revenueChange)):t.first);
  $('code').textContent=t.name(t[market],ticker);
  $('scope').textContent=t.scope+(company==='capcom'?' '+t.seam:'');
  history.replaceState(null,'',caseLink(company,lang,year));
  pick();
  yearChart(rows);
  const info=el('dl');
  const entries=[['sales',fmt.count(r.sales)],['rd',fmt.count(r.rd)],['share',fmt.rate(r.intensity)]];
  if(prev) entries.push(['salesChange',fmt.rate(r.sales/prev.sales-1)],['rdChange',fmt.rate(split?.expenseChange)]);
  for(const [key,value] of entries) info.append(el('dt',t[key]),el('dd',value));
  $('figures').replaceChildren(el('h3',t.year(day.format(new Date(r.end)))),
    el('div',t.rates+' · '+t.units[unit]),info,el('p',t.basis[r.basis]),
    el('p',citation(r)),...(year<r.reportYear?[el('p',t.later)]:[]));
  const note=split?t.contribution(...[split.budget,split.sales,split.total].map(fmt.points)):prev?t.gap:t.first;
  $('case-note').textContent=note+' '+t.companyNote[company];
  $('case-sources').replaceChildren(...(r.salesPage===r.rdPage?[source(r,'rdPage',t.file)]:
    [source(r,'salesPage',t.revenueFile),source(r,'rdPage',t.expenseFile)]));
  $('rule').textContent=t.weight+' '+(r.stock!=null?t.reading(fmt.rate(r.stock),fmt.rate(r.own)):t.tooShort);
}
function versions() {
  const now=filings.capcom.rows.find(r=>r.previous);
  $('versions').replaceChildren(...[now.previous,now].map(r=>{
    const block=el('div');
    block.append(el('h3',r===now?t.newest:t.original),
      el('b',fmt.count(r.rd),'difference'),el('span',t.comparison(t.units.JPY_m,fmt.rate(r.rd/r.sales))),
      el('p',t.basis[r.basis]),source(r,'rdPage',citation(r)));
    return block;
  }));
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
  for(const key of ['rubric','title','ratio','compare','recast','counting','research','caveats']) {
    $(key).textContent=t[key];
  }
  if(t.titleParts) $('title').replaceChildren(...t.titleParts.map(s=>el('span',s)));
  show();
  versions();
  const related=key=>link(topic(key,lang).name+(topic(key,lang).external?' ↗':' →'),topic(key,lang).href);
  $('references').replaceChildren(link(t.openCap,caseLink('capcom',lang,2022)),related('rdMethods'));
  document.querySelector('.pages').replaceChildren(...['investing','cash','reading','overview'].map(related));
}
window.addEventListener('hashchange',render);
render();
