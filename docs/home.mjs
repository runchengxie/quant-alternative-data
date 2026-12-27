import {issueYear} from './annotations.mjs';
import {industries, mapLink, topic, repo} from './library.mjs';
import {constellation} from './orbit.mjs';
import {cohort,copy,featureYear,groups,series,stories,studyLink} from './edition.mjs';

const $=id=>document.getElementById(id);
const params=new URLSearchParams(location.search);
const libraryView=params.get('view')==='library';
const show=constellation($('globe'));
const feature=series.find(row=>row.year===featureYear);
let year=featureYear,lang,t;
let index=Math.max(0,industries.findIndex(s=>s.id===params.get('sector')));

function element(tag,text) {
  const node=document.createElement(tag);
  if (text!==undefined) node.textContent=text;
  return node;
}
function link(key) {
  const item=topic(key,lang);
  const a=element('a',item.name);
  a.href=item.href;
  return a;
}

function selectYear(row) {
  year=row.year;
  issueYear(year);
  $('issue-link').href='issue.html?year='+year+'#'+lang;
  $('issue-link').textContent=topic('issue',lang).name+'　01　↗';
  $('legend').replaceChildren(element('strong',t.year(year)),...row.values.map((n,i)=>{
    const item=element('span',t.keys[i]);
    item.append(element('b',n??t.shortMissing));
    return item;
  }));
  for (const button of $('periods').children) {
    button.setAttribute('aria-pressed',String(Number(button.value)===year));
  }
  $('read-study').href=studyLink(year,lang);
  $('read-study').textContent=t.read(year);
  $('instruction').textContent=t.instruction;
}

function chart() {
  $('measure').textContent=t.measure;
  $('unit').textContent=t.unit(cohort);
  const percent=n=>100*n/cohort+'%';
  $('scale').replaceChildren(...[0,50,100,150,cohort].map(n=>{
    const tick=element('span');
    tick.append(element('b',n));
    tick.style.bottom=percent(n);
    return tick;
  }));
  $('periods').replaceChildren(...series.map(({year:y,values},i)=>{
    const button=element('button');
    button.type='button';
    button.value=y;
    button.setAttribute('aria-label',[t.year(y),...values.map((v,j)=>t.keys[j]+' '+(v??t.missing))].join(', '));
    const bars=element('span');
    bars.setAttribute('aria-hidden','true');
    for (const v of values) {
      const mark=element('i');
      if (v==null) mark.className='missing';
      else mark.style.height=percent(v);
      bars.append(mark);
    }
    const label=element('span');
    label.append(element('span',String(y).slice(0,2)),String(y).slice(2));
    button.append(bars,label);
    button.onclick=()=>selectYear(series[i]);
    button.onkeydown=e=>{
      const target={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:series.length-1}[e.key];
      if(target===undefined) return;
      e.preventDefault();
      if(!series[target]) return;
      $('periods').children[target].focus();
      selectYear(series[target]);
    };
    return button;
  }));
  selectYear(series.find(row=>row.year===year));
}

function frontPage() {
  $('section').textContent=t.section;
  $('headline').textContent=t.headline;
  $('headline').href=studyLink(featureYear,lang);
  $('intro').textContent=t.intro(cohort,feature.values[1]);
  chart();
  $('notes').setAttribute('aria-label',t.notes);
  $('notes').replaceChildren(...stories(lang,decadeData[0].summary).map(story=>{
    const a=element('a'),section=element('div',story.section);
    a.href=story.url;
    section.className='kicker';
    if(story.key==='pilot') {
      const illustration=element('img');
      illustration.src='actuator.svg';
      illustration.alt='';
      illustration.width=416;
      illustration.height=124;
      a.append(illustration);
    }
    a.append(section,element('h2',story.title),element('p',story.text));
    return a;
  }));
}

function preview() {
  const s=industries[index], count=s.view.active(0).length, name=$('networkName');
  name.textContent=s[lang]+' ↗';
  name.href=$('go-map').href=mapLink(s.id,lang);
  $('helpText').textContent=t.help(s.view.reports.length,count);
  show(s,lang);
}
function turn(n) {
  index=(index+n+industries.length)%industries.length;
  preview();
}
function network() {
  $('prev').setAttribute('aria-label',t.previous);
  $('next').setAttribute('aria-label',t.next);
  $('go-map').textContent=t.full;
  $('cases').textContent=t.cases;
  $('cases').href=topic('cases',lang).href;
  const reports=new Set(industries.flatMap(s=>s.view.reports.map(r=>r.sha)));
  const edges=industries.reduce((n,s)=>n+s.view.active(0).length,0);
  $('scope').textContent=t.scope(industries.length,reports.size,edges);
  $('industry-list').replaceChildren(...industries.map(s=>{
    const a=element('a',s[lang]);
    a.href=mapLink(s.id,lang);
    return a;
  }));
  preview();
}
function directory() {
  $('library-title').textContent=t.library;
  $('finder').textContent=t.search;
  $('browse').replaceChildren(...groups.map((group,i)=>{
    const column=element('div');
    column.append(element('h3',t.groups[i]));
    for (const key of group) {
      const a=link(key);
      const mark=element('span',topic(key,lang).external?'↗':'→');
      mark.setAttribute('aria-hidden','true');
      a.append(mark);
      column.append(a);
    }
    return column;
  }));
}
function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title='Filing Atlas · '+(libraryView?t.library:t.title);
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const k of ['network','sector','limits','disclaimer','top']) $(k).textContent=t[k];
  if(!libraryView) frontPage();
  network();
  directory();
  $('todo').href=topic('backlog',lang).href;
  $('todo').textContent=topic('backlog',lang).name+' ↗';
  $('repo').href=repo;
  $('top').href=topic('overview',lang).href;
}
if (libraryView) {
  document.querySelector('.spread').remove();
  $('industry').before($('directory'));
  const title=element('h1');
  title.id='library-title';
  $('library-title').replaceWith(title);
}
$('prev').onclick=()=>turn(-1);
$('next').onclick=()=>turn(1);
$('networkName').setAttribute('aria-live','polite');
$('finder').onclick=()=>$('atlas-query').click();
window.addEventListener('hashchange',render);
render();
