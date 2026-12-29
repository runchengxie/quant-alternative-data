import {reports, example, articleLink, sourceLink, difference, money, groups, sample, same, table, beforeTable, followUp} from './reading-model.mjs';
import {copy,pairText} from './reading-copy.mjs';
import {pairStudy as pairCounts} from './revenue-pairs.mjs';
import {screens,size,alternatives} from './revenue-sensitivity.mjs';
import {comparisons,comparison,change,compareLink,timeline,passes} from './comparatives.mjs';
import {annotate} from './annotations.mjs';
import {topic} from './library.mjs';
import {cashLink} from './cash-model.mjs';

const el=id=>document.getElementById(id);
const make=(kind,text='')=>{
  const node=document.createElement(kind);
  node.textContent=text;
  return node;
};
let selected=-1,afterCheck=true;

function progress(record,lang,item) {
  const at=new URLSearchParams(location.search).get('at');
  const current=timeline(record,at);
  const box=el('timeline');
  box.setAttribute('aria-label',item.choose);
  box.replaceChildren(...current.sources.map((doc,i)=>{
    const btn=make('button');
    btn.type='button';
    const date=make('time',item.dates[i]);
    date.dateTime=doc.date;
    btn.append(date,make('span',item.steps[i]));
    btn.setAttribute('aria-pressed',String(i===current.step));
    btn.onclick=()=>{
      const url=new URL(location.href);
      url.searchParams.set('at',doc.date);
      history.replaceState(history.state,'',url);
      filing(lang,copy[lang]);
      box.children[i].focus({preventScroll:true});
    };
    return btn;
  }));
  return current;
}

function ranges(lang,view,t,n,rate) {
  const scale=make('span');
  scale.className='pair-axis';
  for(let i=0;i<=5;i++)scale.append(make('span',n(i*5)+'%'));
  el('range-caption').textContent=t.caption;
  el('range-head').replaceChildren(make('span',t.ruleChoice),make('span',t.read),scale,make('span',t.range));
  const lines=el('range-lines');
  const focus=lines.contains(document.activeElement);
  const rows=alternatives.map(({pass,bounds:b})=>{
    const row=make('label'),label=make('span'),opt=make('input'),track=make('span'),limits=make('i');
    row.className='pair-row';
    opt.type='radio';
    opt.name='pages';
    opt.value=pass;
    opt.checked=view.pass===pass;
    opt.setAttribute('aria-controls','pair-result pair-bars');
    opt.setAttribute('aria-label',t.choice(t.options[pass],n(b.read),rate(b.low),rate(b.high)));
    opt.onchange=()=>{
      const url=new URL(location.href);
      if(pass==='first')url.searchParams.delete('pages');
      else url.searchParams.set('pages',pass);
      history.replaceState(history.state,'',url);
      pairStudy(lang);
    };
    label.append(opt,make('span',t.options[pass]));
    track.className='pair-track';
    track.setAttribute('aria-hidden','true');
    limits.style.left=b.low*400+'%';
    limits.style.width=(b.high-b.low)*400+'%';
    track.append(limits);
    row.append(label,make('span',n(b.read)),track,make('span',rate(b.low)+' – '+rate(b.high)));
    return row;
  });
  lines.replaceChildren(...rows);
  if(focus)lines.querySelector(':checked').focus({preventScroll:true});
  el('range-note').textContent=t.bounds(n(pairCounts.single),n(view.bounds.unknown));
}

function pairStudy(lang) {
  const t=pairText[lang],s=pairCounts, n=x=>x.toLocaleString(lang);
  const rate=x=>x.toLocaleString(lang,{style:'percent',minimumFractionDigits:2,maximumFractionDigits:2});
  const view=screens(new URLSearchParams(location.search));
  const {numeric,screened}=view.stages;
  el('pair-heading').textContent=t.study;
  el('pair-lead').textContent=t.summary(n(s.pairs),n(size(s.stages.numeric)),n(s.stages.numeric[2]));
  ranges(lang,view,t,n,rate);
  el('date-label').textContent=t.atDate;
  el('pair-result').textContent=t.result(n(size(numeric)),n(numeric[2]),n(size(screened)),n(screened[2]),rate(view.bounds.observed));
  const input=el('limit-date');
  input.checked=view.dated;
  input.onchange=()=>{
    const url=new URL(location.href);
    if(input.checked) url.searchParams.set('record','dated');
    else url.searchParams.delete('record');
    history.replaceState(history.state,'',url);
    pairStudy(lang);
  };
  const line=make('div');
  const cell=(kind,text,role)=>{
    const node=make(kind,text);
    node.setAttribute('role',role);
    return node;
  };
  line.setAttribute('role','row');
  line.className='evidence-head';
  const spacer=make('span');
  spacer.setAttribute('aria-hidden','true');
  const [label,kept,diff]=t.keys.map(text=>cell('span',text,'columnheader'));
  line.append(label,spacer,kept,diff);
  const bars=Object.values(view.stages).map((counts,i)=>{
    const row=make('div'),track=make('span'),equal=make('i'),different=make('i');
    row.setAttribute('role','row');
    track.setAttribute('aria-hidden','true');
    equal.style.width=(100*(counts[0]+counts[1])/s.pairs)+'%';
    different.style.width=(100*counts[2]/s.pairs)+'%';
    track.append(equal,different);
    row.append(cell('span',t.rows[i],'rowheader'),track,cell('b',n(size(counts)),'cell'),cell('b',n(counts[2]),'cell'));
    return row;
  });
  el('pair-bars').replaceChildren(line,...bars);
  el('pair-note').replaceChildren(make('p',t.legend),
    make('p',t.extra(n(view.added),n(view.different),n(view.seen),n(view.seenChanges),n(view.confirmed))),
    make('p',t.headers),make('p',t.rules),make('p',t.rule));
  el('pair-aside').textContent=t.flags;
  const a=s.prompt;
  el('pair-flags').replaceChildren(make('p',t.detail(n(a.different[1]),n(a.equal[0]+a.rounded[0]),
    n(a.different[2]+a.rounded[2]+a.equal[2]))),make('p',t.caution));
  el('pair-method').textContent=t.methods;
  el('pair-method').href=topic('pairMethods',lang).href;
  el('join-method').textContent=t.joinMethods;
  el('join-method').href=topic('joinMethods',lang).href;
  el('period-method').textContent=t.periodMethods;
  el('period-method').href=topic('periodMethods',lang).href;
  const next=topic('business',lang);
  el('business-link').textContent=next.name+' →';
  el('business-link').href=next.href;
}

function marginView(record,current,lang,item) {
  const format=rate=>rate.toLocaleString(lang,{minimumFractionDigits:2,maximumFractionDigits:2})+'%';
  const tr=make('tr'),th=make('th',item.rate);
  th.scope='row';
  tr.className='focus';
  tr.append(th,...current.rates.map((v,i)=>{
    const td=make('td',format(v));
    td.dataset.label=copy[lang].history.columns[i];
    return td;
  }));
  el('entries').append(tr);
  el('annotation').textContent=current.later?item.laterRate:item.originalRate;
  el('number').textContent=format(current.rates.at(-1));
  el('scale').textContent='';
  el('explanation').textContent=item.notes[current.step]??item.note;
  el('standfirst').textContent=item.stages[current.step]??item.intro;
  el('comparative-note').textContent=item.calculation;
  if(current.later) {
    el('margin-experiment').hidden=false;
    const range=el('minimum');
    el('minimum-label').textContent=item.threshold;
    el('minimum-note').textContent=item.demonstration;
    range.oninput=()=>{
      const threshold=Number(range.value);
      const value=format(threshold/100);
      range.setAttribute('aria-valuetext',value);
      el('minimum-value').value=value;
      el('selection').textContent=passes(current,threshold).map((yes,i)=>
        item.selection[i]+' '+item.decisions[Number(yes)]).join('　/　');
    };
    range.oninput();
    el('prompt-link').hidden=false;
    el('prompt-link').textContent=item.prompt;
    el('prompt-link').href=sourceLink({...record.later,page:7});
    el('pair-study').hidden=false;
    pairStudy(lang);
  }
}

function versionView(record,lang,t) {
  const h=t.history,item=h.items[record.id];
  const current=record.steps?progress(record,lang,item):null;
  const title=current&&!current.later?item.earlier:item.title;
  el('folio').textContent=record.code;
  el('title').textContent=title;
  document.title=title+' · Filing Atlas';
  if(!current) el('standfirst').textContent=item.intro;
  el('years').hidden=false;
  el('year-label').textContent=h.choose;
  const select=el('year');
  select.replaceChildren(...comparisons.map(c=>new Option(h.items[c.id].name,c.id)));
  select.value=record.id;
  select.onchange=()=>{
    history.replaceState(history.state,'',compareLink(comparison(select.value),lang));
    annotate(lang);
    filing(lang,t);
  };
  el('spread').classList.add('paired');
  el('issuer').textContent=item.name;
  el('label').textContent=h.heading;
  el('units').textContent=h.columns[0];
  el('later').hidden=!!current&&!current.later;
  el('later').textContent=h.columns[1];
  el('entries').replaceChildren(...(current?.rows??record.rows).map((row,i)=>{
    const tr=make('tr'),th=make('th',item.labels[i]??item.profit);
    th.scope='row';
    if(!current&&i===record.index) tr.className='focus';
    tr.append(th,...row.map((amount,column)=>{
      const td=make('td',money(amount,0,lang));
      td.dataset.label=h.columns[column];
      return td;
    }));
    return tr;
  }));
  el('sources').replaceChildren(...(current?.visible??[record.original,record.later]).map((doc,i)=>{
    const date=new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',{dateStyle:'medium',timeZone:'UTC'});
    const page=doc.through?doc.page+'–'+doc.through:doc.page;
    const link=make('a',(item.steps??h.columns)[i]+' · '+date.format(new Date(doc.date))+' · '+h.source(page));
    link.href=sourceLink(doc);
    return link;
  }));
  el('spread').hidden=current?.step===-1;
  if(el('spread').hidden) {
    el('standfirst').textContent=item.unavailable;
    el('entries').replaceChildren();
    el('number').textContent=el('explanation').textContent='';
    return;
  }
  if(current) return marginView(record,current,lang,item);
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
  el('timeline').hidden=!pair?.steps;
  el('margin-experiment').hidden=true;
  el('prompt-link').hidden=el('pair-study').hidden=true;
  el('results').hidden=el('checks').hidden=!!pair?.steps;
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

// A link with a named reading pass opens the comparison, an issuer link
// still opens the filing. Leave browser history restoration alone.
const opening=new URLSearchParams(location.search);
if(!el('pair-study').hidden&&alternatives.some(v=>v.pass===opening.get('pages'))
    &&performance.getEntriesByType('navigation')[0]?.type==='navigate'){
  requestAnimationFrame(()=>el('pair-study').scrollIntoView({block:'start'}));
}
