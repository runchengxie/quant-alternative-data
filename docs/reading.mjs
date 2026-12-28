import {reports, example, articleLink, sourceLink, difference, money, groups, sample, same, table, beforeTable, followUp} from './reading-model.mjs';
import {copy} from './reading-copy.mjs';
import {comparisons,comparison,change,compareLink} from './comparatives.mjs';
import {topic} from './library.mjs';
import {cashLink} from './cash-model.mjs';

const el=id=>document.getElementById(id);
const make=(kind,text='')=>{
  const node=document.createElement(kind);
  node.textContent=text;
  return node;
};
let selected=-1,afterCheck=true;

function versionView(record,lang,t) {
  const h=t.history,item=h.items[record.id];
  el('folio').textContent=record.code;
  el('title').textContent=item.title;
  document.title=item.title+' · Filing Atlas';
  el('standfirst').textContent=item.intro;
  el('years').hidden=false;
  el('year-label').textContent=h.choose;
  const select=el('year');
  select.replaceChildren(...comparisons.map(c=>new Option(h.items[c.id].name,c.id)));
  select.value=record.id;
  select.onchange=()=>{
    history.replaceState(history.state,'',compareLink(comparison(select.value),lang));
    filing(lang,t);
  };
  el('spread').classList.add('paired');
  el('issuer').textContent=item.name;
  el('label').textContent=h.heading;
  el('units').textContent=h.columns[0];
  el('later').hidden=false;
  el('later').textContent=h.columns[1];
  el('entries').replaceChildren(...record.rows.map((row,i)=>{
    const tr=make('tr'),th=make('th',item.labels[i]);
    th.scope='row';
    if(i===record.index) tr.className='focus';
    tr.append(th,...row.map((amount,column)=>{
      const td=make('td',money(amount,0,lang));
      td.dataset.label=h.columns[column];
      return td;
    }));
    return tr;
  }));
  el('sources').replaceChildren(...[record.original,record.later].map((doc,i)=>{
    const date=new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',{dateStyle:'medium',timeZone:'UTC'});
    const page=doc.through?doc.page+'–'+doc.through:doc.page;
    const link=make('a',h.columns[i]+' · '+date.format(new Date(doc.date))+' · '+h.source(page));
    link.href=sourceLink(doc);
    return link;
  }));
  el('annotation').textContent=h.difference;
  el('number').textContent=(change(record)/(lang==='zh'?1e6:1e8)).toLocaleString(lang,
    {minimumFractionDigits:2,maximumFractionDigits:2});
  el('scale').textContent=t.small;
  el('explanation').textContent=item.note;
  el('comparative-note').textContent=h.intro;
}

function filing(lang,t) {
  const params=new URLSearchParams(location.search);
  const pair=comparison(params.get('compare'));
  const report=example(params.get('code'));
  const current=example(report.code,params.get('year'));
  el('series').textContent=t.series;
  el('cases').setAttribute('aria-label',t.cases);
  el('cases').replaceChildren(...reports.map((report,i)=>{
    const a=make('a');
    a.append(make('span','0'+(i+1)),t.topics[report.code].tab);
    a.href=articleLink(report.code,lang);
    if(!pair&&report.code===current.code) {
      a.setAttribute('aria-current','page');
      a.href=articleLink(current.code,lang,current.year);
    }
    return a;
  }));
  const link=make('a');
  link.append(make('span','0'+(reports.length+1)),t.history.tab);
  link.href=compareLink(pair??comparisons[0],lang);
  if(pair) link.setAttribute('aria-current','page');
  el('cases').append(link);
  if(pair) return versionView(pair,lang,t);
  const fiscal=t.fiscal(current.year??2024);
  const item=t.topics[current.code];
  el('folio').textContent=current.code+'   /   '+fiscal;
  el('title').textContent=item.title;
  document.title=item.title+' · Filing Atlas';
  el('standfirst').textContent=item.intro;
  el('years').hidden=!report.prior;
  if(report.prior) {
    el('year-label').textContent=t.year;
    const select=el('year');
    select.replaceChildren(...[report.prior.year,report.year].map(y=>new Option(String(y),String(y))));
    select.value=String(current.year);
    select.onchange=()=>{
      history.replaceState(history.state,'',articleLink(current.code,lang,select.value));
      filing(lang,t);
    };
  }
  el('issuer').textContent=current[lang]+'  /  '+fiscal;
  el('label').textContent=item.label??t.label;
  el('units').textContent=t.units[current.scale===6?1:0];
  el('entries').replaceChildren(...current.entries.map((amount,i)=>{
    const tr=make('tr'),th=make('th',item.labels[i]);
    th.scope='row';
    if(i&&current.entries.length===4) tr.classList.add('part');
    if(i===1&&current.measure==='line') tr.classList.add('focus');
    tr.append(th,make('td',money(amount,current.scale,lang)));
    return tr;
  }));
  el('filing').href=sourceLink(current);
  el('filing').textContent=t.page(current.page);
  if(current.notePage) {
    const note=make('a',t.page(current.notePage));
    note.href=sourceLink({...current,page:current.notePage});
    const study=make('a',t.cashLink);
    study.href=cashLink('tagen',2024,lang,true);
    el('comparative-note').replaceChildren(note,make('br'),study);
  }
  el('as-of').textContent=t.date+'  '+new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',
    {dateStyle:'medium',timeZone:'UTC'}).format(new Date(current.date));
  el('annotation').textContent=item.annotation;
  const gap=difference(current);
  const line=current.measure==='line';
  const divisor=line?(lang==='zh'?1e6:1e8):(lang==='zh'?1e10:1e11);
  el('number').textContent=gap===null?t.blank:current.measure==='expense'?money(gap,6,lang):
    (gap/divisor).toLocaleString(lang,{minimumFractionDigits:2,maximumFractionDigits:2});
  el('scale').textContent=gap===null?'':line?t.small:current.measure==='expense'?t.million:t.billion;
  el('explanation').textContent=item.notes?.[current.year]??item.note;
}

function draw(t) {
  el('count-title').textContent=t.countTitle(same,sample);
  el('population').textContent=t.population;
  el('sheet').replaceChildren(...groups.flatMap(([id,n])=>Array.from({length:n},()=>{
    const mark=make('i');
    mark.className=id;
    return mark;
  })));
  el('caption').textContent=t.caption;
  function highlight(index) {
    selected=index;
    if(index===-1) delete el('sheet').dataset.group;
    else el('sheet').dataset.group=groups[index][0];
    const buttons=el('legend').children;
    for(let i=0;i<buttons.length;i++) buttons[i].setAttribute('aria-pressed',String(i===index));
    el('diagnostic').textContent=index===-1?t.guide:t.details[index];
  }
  el('legend').replaceChildren(...groups.map(([id,n],i)=>{
    const button=make('button'),mark=make('i');
    mark.className=id;
    button.append(mark,t.legend[i],make('b',String(n)));
    button.onclick=()=>highlight(i===selected?-1:i);
    return button;
  }));
  highlight(selected);
  el('limit').textContent=t.limit;
}

function updateTable(t) {
  el('review-note').textContent=(afterCheck?t.review:t.pending)(followUp);
  const rows=afterCheck?table:beforeTable;
  el('other-fields').replaceChildren(...rows.map(([key,...values])=>{
    const row=make('tr'),name=make('th',t.fields[key]);
    name.scope='row';
    row.append(name,...values.map(v=>make('td',String(v))));
    return row;
  }));
}

function rest(lang,t) {
  el('other-title').textContent=t.otherTitle;
  el('failed').textContent=t.failed;
  el('other-head').replaceChildren(...t.columns.map(name=>{
    const th=make('th',name);
    th.scope='col';
    return th;
  }));
  el('round-label').textContent=t.roundLabel;
  const round=el('round');
  round.replaceChildren(...t.rounds.map((name,i)=>new Option(name,String(i))));
  round.value=afterCheck?'1':'0';
  round.onchange=()=>{
    afterCheck=round.value==='1';
    updateTable(t);
  };
  updateTable(t);
  el('conflict').href=articleLink('000090',lang);
  el('conflict').textContent=t.conflict;
  el('rd').textContent=t.rd;
  for(const [id,key] of [['coverage','coverage'],['method','recovery'],['baseline','parse']]) {
    el(id).href=topic(key,lang).href;
    el(id).textContent=t[id];
  }
}

function render() {
  const lang=location.hash==='#zh'?'zh':'en',t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  el('switch').textContent=lang==='zh'?'English':'中文';
  el('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  filing(lang,t);
  draw(t);
  rest(lang,t);
}
window.addEventListener('hashchange',render);
render();
