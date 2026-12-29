import {topic} from './library.mjs';
import {format, growthState, markets, observations, researchLink, salesLink, selected, stages} from './growth-model.mjs';
import {chartLabels, drawGrowth, el} from './growth-plot.mjs';
import {caseLink} from './rd-companies.mjs';
import {text} from './growth-copy.mjs';

const $=id=>document.getElementById(id);
let state=growthState(new URLSearchParams(location.search)), lang, fmt, t, labels;

function update(next) {
  state=next;
  history.replaceState(null,'',researchLink(state,lang));
  display();
}

function sample() {
  const {year,market}=state, {groups:g,n,current}=selected(market,year);
  const note=market==='US'&&year===2022?t.exception(fmt.count(n),fmt.rank(current)):t.explanation;
  const diff=(g.high-g.low)*100;
  $('sample').replaceChildren(el('h3',t.sample),el('b',fmt.points(diff),'difference'),
    el('div',t.points),el('p',t.positions(fmt.count(g.size),fmt.count(g.high_missing),
      fmt.count(g.low_missing),year?t.single:t.together)),el('p',note));
}

function coefficient(value,market) {
  const track=el('span',undefined,'coef '+market);
  if(Number.isFinite(value)) {
    const bar=el('i');
    bar.style.width=Math.abs(value)/.8*100+'%';
    if(value<0) track.classList.add('negative');
    track.append(bar);
  }
  track.append(el('b',fmt.rank(value)));
  return track;
}

function ranks() {
  const rows=markets.map(m=>selected(m,state.year));
  const header=el('div',undefined,'coef-row');
  header.append(el('span',labels.period(state.year)),...markets.map(m=>el('span',labels[m])));
  const entries=stages.map((key,i)=>{
    const b=el('button',undefined,'coef-row');
    b.type='button';
    b.setAttribute('aria-pressed',String(key===state.stage));
    b.setAttribute('aria-label',[t.stages[i],...markets.map((m,j)=>labels[m]+' '+fmt.rank(rows[j][key]))].join(', '));
    b.append(el('span',t.stages[i]),...rows.map((r,j)=>coefficient(r[key],markets[j])));
    b.onclick=()=>{
      state.stage=key;
      history.replaceState(null,'',researchLink(state,lang));
      explain();
    };
    return b;
  });
  $('coefficients').replaceChildren(header,...entries);
  function explain() {
    const i=stages.indexOf(state.stage);
    entries.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
    $('explanation').replaceChildren(el('h3',t.stages[i]),el('p',t.explain[i]),
      el('p',t.matched(...rows.map(r=>fmt.count(r.n)))));
  }
  explain();
}

function display() {
  $('sales-link').href=salesLink(state,lang);
  $('sales-link').textContent=t.checkSales;
  drawGrowth($('groups'),state,lang,update);
  sample();
  ranks();
}

function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=text[lang];
  labels=chartLabels[lang];
  fmt=format(lang);
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['rubric','title','answer','premise','sensitivity','logic','axis','denominator',
    'example','price','test','gaps','boundary','selection','timing','spark','innovation']) $(key).textContent=t[key];
  if(t.titleParts) $('title').replaceChildren(...t.titleParts.map(s=>el('span',s)));
  const cn=observations('CN').at(-1);
  $('multiple').textContent=t.multiple(fmt.rank(cn.valuation.industry),fmt.rank(cn.valuation.current));
  const ranges=markets.map(k=>selected(k,null).leave_one_out.map(fmt.rank).join(lang==='zh'?' 至 ':' to '));
  $('robust').replaceChildren(el('h3',t.robust),el('p',t.range(...ranges)),el('p',t.control(fmt.rank(cn.full))));
  $('gaps').href=topic('exits',lang).href;
  $('example').href=caseLink('nintendo',lang,2025);
  const method=topic('rdMethods',lang);
  $('method').href=method.href;
  $('method').textContent=method.name+' ↗';
  document.querySelector('.pages').replaceChildren(...['gross','business','spending','cash','vintage','overview'].map(k=>{
    const page=topic(k,lang),link=el('a',page.name);
    link.href=page.href;
    return link;
  }));
  display();
}
window.addEventListener('hashchange',render);
render();
