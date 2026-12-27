import {issueYear} from './annotations.mjs';
import {series,cohort} from './edition.mjs';
import {issue,leaf} from './issue-model.mjs';

const $=id=>document.getElementById(id);
let selected=Number(new URLSearchParams(location.search).get('year'));
const strokes=Array.from({length:cohort},(_,i)=>{
  const path=document.createElementNS('http://www.w3.org/2000/svg','path');
  path.setAttribute('d',leaf(i));
  $('book').append(path);
  return path;
});
const buttons=series.map(({year},i)=>{
  const b=document.createElement('button');
  b.textContent=year;
  b.onclick=()=>{
    selected=year;
    const url=new URL(location.href);
    url.searchParams.set('year',year);
    history.replaceState(null,'',url);
    render();
  };
  b.onkeydown=e=>{
    const next={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:series.length-1}[e.key];
    if(next===undefined)return;
    e.preventDefault();
    buttons[next]?.focus();
    buttons[next]?.click();
  };
  $('years').append(b);
  return b;
});
function render(){
  const lang=location.hash==='#zh'?'zh':'en';
  const {t,year,period,original,caption,articles}=issue(lang,selected);
  issueYear(year);
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.edition+' · Filing Atlas';
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  $('date').textContent=new Intl.DateTimeFormat(lang,{dateStyle:'long',timeZone:'UTC'}).format(new Date($('date').dateTime))+' UTC';
  $('rubric').textContent='01　/　'+t.edition;
  $('year').textContent=period;
  $('title').textContent=t.head;
  $('question').textContent=t.intro;
  $('heading').textContent=t.cover;
  $('caption').textContent=caption;
  $('years').setAttribute('aria-label',t.pick);
  buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(series[i].year===year)));
  strokes.forEach((s,i)=>s.classList.toggle('paired',i<original));
  $('stories').replaceChildren(...articles.map(([title,body,href],i)=>{
    const li=document.createElement('li'), a=document.createElement('a');
    const h=document.createElement('h3'), p=document.createElement('p');
    a.href=href;
    a.dataset.number=String(i+1).padStart(2,'0');
    h.textContent=title;
    p.textContent=body;
    a.append(h,p);
    li.append(a);
    return li;
  }));
}
window.addEventListener('hashchange',render);
render();
