import {reports, example, articleLink, sourceLink, difference, money, groups, sample, same, table} from './reading-model.mjs';
import {copy} from './reading-copy.mjs';
import {topic} from './library.mjs';

const el=id=>document.getElementById(id);
const make=(kind,text='')=>{
  const node=document.createElement(kind);
  node.textContent=text;
  return node;
};
const current=example(new URLSearchParams(location.search).get('code'));
let selected=-1;

function filing(lang,t) {
  const item=t.topics[current.code];
  el('series').textContent=t.series;
  el('folio').textContent=current.code+'   /   '+t.fiscal;
  el('title').textContent=item.title;
  document.title=item.title+' · Filing Atlas';
  el('standfirst').textContent=item.intro;
  el('cases').setAttribute('aria-label',t.cases);
  el('cases').replaceChildren(...reports.map((report,i)=>{
    const a=make('a');
    a.append(make('span','0'+(i+1)),t.topics[report.code].tab);
    a.href=articleLink(report.code,lang);
    if(report===current) a.setAttribute('aria-current','page');
    return a;
  }));
  el('issuer').textContent=current[lang]+'  /  '+t.fiscal;
  el('label').textContent=t.label;
  el('units').textContent=t.units[current.scale===6?1:0];
  el('entries').replaceChildren(...current.entries.map((amount,i)=>{
    const tr=make('tr'),th=make('th',item.labels[i]);
    th.scope='row';
    if(i&&current.code==='600875') tr.className='part';
    tr.append(th,make('td',money(amount,current.scale,lang)));
    return tr;
  }));
  el('filing').href=sourceLink(current);
  el('filing').textContent=t.page(current.page);
  el('as-of').textContent=t.date+'  '+new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',
    {dateStyle:'medium',timeZone:'UTC'}).format(new Date(current.date));
  el('annotation').textContent=item.annotation;
  const gap=difference(current);
  el('number').textContent=current.measure==='expense' ? money(gap,6,lang) :
    (gap/(lang==='zh'?1e10:1e11)).toLocaleString(lang,{minimumFractionDigits:2,maximumFractionDigits:2});
  el('scale').textContent=current.measure==='expense'?t.million:t.billion;
  el('explanation').textContent=item.note;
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

function rest(lang,t) {
  el('other-title').textContent=t.otherTitle;
  el('failed').textContent=t.failed;
  el('other-head').replaceChildren(...t.columns.map(name=>{
    const th=make('th',name);
    th.scope='col';
    return th;
  }));
  el('other-fields').replaceChildren(...table.map(([key,...values])=>{
    const row=make('tr'),name=make('th',t.fields[key]);
    name.scope='row';
    row.append(name,...values.map(v=>make('td',String(v))));
    return row;
  }));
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
