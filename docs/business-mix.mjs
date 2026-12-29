import {el} from './growth-plot.mjs';
import {player} from './playback.mjs';
import {topic} from './library.mjs';
import {copy} from './business-mix-copy.mjs';
import {choose,inspect,primary,versions,dates,visibleYears,jump,bridge} from './business-mix-model.mjs';

const $=id=>document.getElementById(id);
const link=(label,href)=>Object.assign(el('a',label),{href});
const params=new URLSearchParams(location.search);
let {v,year}=choose(params);
let assets=params.get('basis')==='assets';
let lang,t,decimal,day;

const pct=x=>decimal.format(x)+'%';
const cash=fen=>decimal.format(fen/100);
const short=fen=>decimal.format(fen/(lang==='zh'?1e6:1e8));
const date=i=>day.format(new Date(dates[i]));
const playback=player({
  frames:()=>visibleYears(v),current:()=>year,show:next=>{year=next;update()},
  status:running=>{
    $('play').textContent=running?t.pause:t.play;
    $('play').setAttribute('aria-pressed',String(running));
    $('detail').setAttribute('aria-live',running?'off':'polite');
  }
});

function metric(row) {
  return assets?[row.total.ratio,row.main.ratio]:[row.salesShare,row.profitShare];
}

function chart() {
  const labels=t.legend[Number(assets)],max=assets?10:25;
  $('key').replaceChildren(...labels.map(text=>el('span',text)));
  $('scope').textContent=assets?t.scale:t.scope;
  const axis=el('div',undefined,'axis');
  axis.setAttribute('aria-hidden','true');
  for(let n=0;n<=5;n++)axis.append(el('span',String(n*max/5)+'%'));
  $('plot').replaceChildren(axis);
  for(const y of visibleYears(v)) {
    const row=el('button'),values=metric(inspect(v,y));
    row.type='button';
    row.onclick=()=>playback.seek(y);
    row.value=y;
    row.setAttribute('aria-label',t.year(y)+'. '+labels.map((label,i)=>label+' '+pct(values[i])).join('. '));
    row.append(el('span',String(y)));
    for(const value of values) {
      const line=el('span'),bar=el('i');
      bar.style.width=value*100/max+'%';
      line.append(bar);
      row.append(line,el('b',pct(value)));
    }
    $('plot').append(row);
  }
}

function accounts(d) {
  const source=primary(v,year),doc=versions[source.index];
  const text=t.year(year)+'　/　'+t.numberLabel;
  $('figures').textContent=t.figures+'　'+text;
  $('asof').textContent=t.era+' · '+date(source.index);
  const headings=el('tr'),head=el('thead'),body=el('tbody');
  for(const text of t.columns)headings.append(Object.assign(el('th',text),{scope:'col'}));
  head.append(headings);
  for(const [name,r] of [[t.main,d.main],[t.other,d.other],[t.all,d.total]]) {
    const tr=el('tr');
    tr.append(Object.assign(el('th',name),{scope:'row'}));
    [cash(r.revenue),cash(r.cost),cash(r.profit),pct(r.margin)].forEach((value,i)=>{
      const td=el('td',value);
      td.dataset.label=t.columns[i+1];
      tr.append(td);
    });
    body.append(tr);
  }
  document.querySelector('table').replaceChildren(head,body);
  $('balance').textContent=t.balance+'　'+cash(d.assets);
  $('sources').replaceChildren(
    link(t.noteLink+' · '+t.page(doc.note),source.note),
    link(t.incomeLink+' · '+t.page(doc.statement),source.statement),
    link(t.assetLink+' · '+t.page(doc.balance),source.balance));
  if(year===2023)$('sources').append(link(t.priorLink+' · '+t.page(7),doc.url+'#page=7'));
}

function update(write=true) {
  if(write)history.replaceState(history.state,'',jump(v,year,lang,assets?'assets':'share'));
  $('scrub').value=year;
  $('scrub').setAttribute('aria-valuetext',t.year(year));
  $('current').value=year;
  const d=inspect(v,year);
  for(const btn of $('plot').querySelectorAll('button'))btn.setAttribute('aria-pressed',String(+btn.value===year));
  $('focus').textContent=t.year(year)+' · '+(assets?t.spread:t.detail);
  $('value').textContent=assets?decimal.format(d.other.ratio):pct(d.other.margin);
  $('unit').textContent=assets?t.pp:'';
  $('explain').textContent=assets?t.influence(pct(d.total.ratio),pct(d.main.ratio)):
    t.margin(short(d.other.revenue),short(d.other.cost),short(d.other.profit));
  const delta=bridge(v,year);
  $('history').textContent=delta?t.change[year-2024](short(Math.abs(delta.main)),short(Math.abs(delta.other))):t.history;
  if(delta) {
    const ref=primary(v,year-1);
    $('history').append(' ',link(t.changeSource+' ↗',ref.note));
  }
  accounts(d);
}

function display(write) {
  const hasData=v>=0;
  $('title').textContent=hasData?t.title:t.emptyTitle;
  document.title=$('title').textContent+' · Filing Atlas';
  $('answer').textContent=hasData?t.answer:t.empty;
  [...$('editions').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===v)));
  $('article').hidden=!hasData;
  if(!hasData)return;
  if(!visibleYears(v).includes(year))year=2024;
  $('scrub').max=visibleYears(v).at(-1);
  [...$('basis').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===Number(assets))));
  const source=primary(v,2024);
  $('evidence').textContent=t.editionText[v];
  $('fraction').textContent=pct(inspect(v,2024).productShare);
  $('products').replaceChildren(link(t.productLink+' · '+t.page(15),source.product));
  if(source.notice)$('products').append(link(t.notice,source.notice));
  chart();
  update(write);
}

function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  const locale=lang==='zh'?'zh-CN':'en-GB';
  decimal=new Intl.NumberFormat(locale,{minimumFractionDigits:2,maximumFractionDigits:2});
  day=new Intl.DateTimeFormat(locale,{dateStyle:'medium',timeZone:'UTC'});
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  playback.pause();
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['rubric','chart','editionHeading','product','productName','productYear','finding','hypothesis','question'])
    $(key).textContent=t[key];
  $('editions').setAttribute('aria-label',t.versions);
  $('editions').replaceChildren(...t.vintages.map((title,i)=>{
    const b=el('button');
    const time=el('time',date(i));
    time.dateTime=dates[i];
    b.append(time,el('span',title));
    b.onclick=()=>{playback.pause();v=i;display(true)};
    return b;
  }));
  $('basis').setAttribute('aria-label',t.selectMetric);
  [...$('basis').children].forEach((b,i)=>{
    b.textContent=t.metric[i];
    b.onclick=()=>{playback.pause();assets=Boolean(i);display(true)};
  });
  $('play').onclick=playback.toggle;
  $('scrub').setAttribute('aria-label',t.choose);
  $('scrub').oninput=e=>playback.seek(+e.target.value);
  $('methods').href=topic('businessMethods',lang).href;
  $('methods').textContent=t.method;
  const nav=document.querySelector('.pages');
  nav.setAttribute('aria-label',t.links);
  nav.replaceChildren(link(topic('gross',lang).name+' →',topic('gross',lang).href),
    link(t.caseLink+' →','reading.html?compare=000789#'+lang),
    ...['inventory','cashForecast','overview'].map(k=>{
      const other=topic(k,lang);
      return link(other.name+' →',other.href);
    }));
  display(false);
}

window.addEventListener('hashchange',render);
for(const event of ['pagehide','beforeprint'])window.addEventListener(event,playback.pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)playback.pause()});
render();
