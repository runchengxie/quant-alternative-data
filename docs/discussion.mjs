import {topic} from './library.mjs';
import {comparisons} from './discussion-data.mjs';
import {years,pairs,choice,source,discussionLink} from './discussion-pages.mjs';
import {text} from './discussion-copy.mjs';
import {choices,el} from './growth-plot.mjs';

const $=id=>document.getElementById(id);
let state=choice(new URLSearchParams(location.search));
let lang,t,num,decimal,date;

function meter(value) {
  const bar=el('i'), ink=el('b');
  bar.setAttribute('aria-hidden','true');
  ink.style.width=(100*value)+'%';
  bar.append(ink);
  return bar;
}
function select(changes,focus) {
  state=choice(new URLSearchParams({code:state.pair.code,sample:state.sample,...changes}));
  history.replaceState(null,'',discussionLink(state,lang));
  view();
  document.querySelector(focus)?.focus({preventScroll:true});
}
function sample() {
  const {sample,year}=state, entries=comparisons[sample].years;
  $('switcher').replaceChildren(choices(['audit','archive'].map(k=>[k,t[k]]),sample,t.sample,
    key=>select({sample:key},'#switcher [aria-pressed=true]')));
  const change=y=>select({year:y,code:''},'#years [aria-pressed=true]');
  $('years').replaceChildren(...years.map((y,i)=>{
    const row=entries[y], total=row.measured+row.changed+row.failed;
    const b=el('button');
    b.type='button';
    b.setAttribute('aria-pressed',String(y===year));
    b.setAttribute('aria-label',t.period(y)+', '+t.count(num(row.measured),num(total)));
    b.append(String(y),meter(row.measured/total),el('span',num(row.measured)+' / '+num(total)));
    b.onclick=()=>change(y);
    b.onkeydown=e=>{
      const j={ArrowUp:i-1,ArrowDown:i+1,Home:0,End:years.length-1}[e.key];
      if(j===undefined) return;
      e.preventDefault();
      if(years[j]) change(years[j]);
    };
    return b;
  }));
  $('denominator').textContent=sample==='archive'?t.census:t.subset;
  const r=entries[year];
  const notes=[t.loss(r.changed&&num(r.changed),r.failed&&num(r.failed))];
  if(year===2021) notes.push(t.shift);
  if(sample==='archive') notes.push(t.filed(num(r.files),num(r.noPrior),r.repeated&&num(r.repeated)));
  $('missing').replaceChildren(el('h3',t.period(year)),
    el('b',t.count(num(r.measured),num(r.measured+r.changed+r.failed)),'summary'),
    ...notes.map(s=>el('p',s)));
  const pending=el('p',t.empty);
  $('estimates').replaceChildren(el('h3',t.period(year)+' · '+t.label),pending);
  $('rank').replaceChildren();
  $('rank').hidden=!r.measured;
  if(!r.measured) return;
  pending.remove();
  for (const key of ['raw','masked']) {
    const block=el('div',undefined,'level '+key);
    block.append(t[key],meter(r[key]),el('span',decimal(r[key])));
    $('estimates').append(block);
  }
  $('estimates').append(el('p',t.size(num(r.measured),num(r.characters)),'grid-caption'));
  $('rank').append(el('h3',t.rank),el('p',t.rankText(decimal(r.rank),num(r.decreased),num(r.increased))));
}
function evidence() {
  const {pair,year}=state;
  const label=el('label',t.year), menu=el('select');
  menu.id='case-year';
  menu.replaceChildren(...years.map(y=>new Option(String(y),String(y),false,y===year)));
  menu.onchange=()=>select({year:menu.value,code:''},'#case-year');
  label.append(menu);
  const options=pairs.filter(r=>r.year===year).map(r=>[r.code,r[lang]+' · '+r.code]);
  $('cases').replaceChildren(label,choices(options,pair.code,t.company,
    code=>select({code},'#cases [aria-pressed=true]')));
  $('evidence').replaceChildren(...pair.sides.map((report,i)=>{
    const panel=el('div',undefined,'detail'), y=year-1+i;
    const when=el('time',t.date(date(new Date(report.date))));
    when.dateTime=report.date;
    panel.append(when,el('h3',t.report(pair[lang],y)));
    ['start','end'].forEach((key,j)=>{
      const page=j?report.stop:report.start;
      const name=y===2025&&j?t.extended:t.headings[report.kind][j];
      const link=el('a',t[key]+' · '+name+' · '+t.page(page)+' ↗');
      link.href=source(report,page);
      panel.append(link);
    });
    return panel;
  }));
  $('reading').textContent=t.notes[pair.code]??(pair.status==='different_section'?t.different:
    year===2025?t.newer:t.comparable);
}
function view() {
  sample();
  evidence();
}
function render() {
  lang=location.hash==='#zh'?'zh':'en';
  const locale=lang==='zh'?'zh-CN':'en-GB';
  t=text[lang];
  num=new Intl.NumberFormat(locale).format;
  decimal=new Intl.NumberFormat(locale,{maximumFractionDigits:3,minimumFractionDigits:3}).format;
  date=new Intl.DateTimeFormat(locale,{dateStyle:'long',timeZone:'UTC'}).format;
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title.join('')+' · Filing Atlas';
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  $('title').replaceChildren(...t.title.map((part,i)=>lang==='zh'&&i?
    el('span',part):document.createTextNode(part)));
  for(const id of ['rubric','answer','heading','guide','attribution','measure','review','check','further']) {
    $(id).textContent=t[id];
  }
  $('limits').textContent=t.limitText;
  const methods=topic('discussionMethods',lang);
  $('method').textContent=methods.name+' ↗';
  $('method').href=methods.href;
  document.querySelector('.pages').replaceChildren(...['changes','reading','investing','overview'].map(k=>{
    const item=topic(k,lang),link=el('a',item.name);
    link.href=item.href;
    return link;
  }));
  view();
}
window.addEventListener('hashchange',render);
render();
