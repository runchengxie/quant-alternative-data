import {cover as lossCover} from './spread-chart.mjs';
import {view as lossView,isPairs} from './spread-model.mjs';
import {cover as cashPairs} from './pair-chart.mjs';
import {view as pairView,previousList} from './pair-model.mjs';
import {mount as drawLists} from './rd-selection-chart.mjs';
import {copy as listCopy} from './rd-selection-copy.mjs';
import {isRankCover,view as listView} from './rd-selection-model.mjs';
import {copy as editions} from './inventory-copy.mjs';
import {view as rankView,sync as syncRanks,openStudy as rankStudy} from './rank-model.mjs';
import {captions,cover as drawRanks} from './rank-cover.mjs';
import {view as inventoryView,detailLink,sync} from './inventory-model.mjs';
import {drawPlot} from './inventory-plot.mjs';
import {plot as drawProfit} from './gross-plot.mjs';
import {copy as profitCopy} from './gross-copy.mjs';
import {choose,number,summary,sync as syncProfit,openStudy} from './gross-model.mjs';
import {drawGrowth} from './growth-plot.mjs';
import {growthState,researchLink,salesLink,slower} from './growth-model.mjs';
import {industries, mapLink, topic, repo} from './library.mjs';
import {constellation} from './orbit.mjs';
import {copy,groups,stories} from './edition.mjs';
import {annual,cashLink,companyYear,formatAmount,issuerName,names,signedTotal} from './cash-model.mjs';

const $=id=>document.getElementById(id);
const params=new URLSearchParams(location.search);
const pairs=pairView(params,true),loss=lossView(params,true);
const earlier=params.get('story')==='growth'||params.has('market')||params.has('year')&&!params.has('company');
const inventoryCover=params.get('story')==='inventory'||params.has('company')||params.has('metric');
const profit=choose(params);
const profitCover=params.get('story')==='gross'||params.has('test')||params.has('sample');
const rank=rankView(params,true),list=listView(params,true);
const stock=inventoryView(params);
const libraryView=params.get('view')==='library';
const show=constellation($('globe'));
let view=growthState(params),lang,t;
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

function chart() {
  const url=researchLink(view,lang);
  $('follow').textContent=t.follow;
  $('follow').href=salesLink(view,lang);
  for(const id of ['issue-link','headline']) $(id).href=url;
  drawGrowth($('comparison'),view,lang,next=>{
    view=next;
    const active=new URL(location.href);
    active.searchParams.set('market',view.market);
    if(view.year) active.searchParams.set('year',view.year);
    else active.searchParams.delete('year');
    history.replaceState(null,'',active);
    chart();
  },url);
}

function inventoryStory() {
  const cover=editions[lang];
  $('section').textContent=cover.markets;
  $('issue-link').textContent=cover.issue;
  $('headline').replaceChildren(...cover.headline.map(part=>element('span',part)));
  $('intro').textContent=cover.examples[stock.id]?.[1]??cover.intro;
  $('comparison').className='stock-chart';
  $('newer').hidden=false;
  $('newer').textContent=topic('mix',lang).name+' →';
  $('newer').href='inventory-mix.html?company='+stock.id+'&year='+stock.year+'#'+lang;
  $('follow').textContent=cover.previous;
  $('follow').href='index.html?story=growth#'+lang;
  for(const id of ['issue-link','headline'])$(id).href=detailLink(stock,lang);
  drawPlot($('comparison'),stock,lang,(change,focus)=>{
    Object.assign(stock,change);
    const active=new URL(location.href);
    sync(active.searchParams,stock);
    history.replaceState(null,'',active);
    inventoryStory();
    $('comparison').querySelector(focus).focus({preventScroll:true});
  },true);
}

function selectionStory() {
  const c=listCopy[lang];
  document.querySelector('.lead').dataset.feature='selection';
  $('section').textContent=c.area;
  $('issue-link').textContent=c.issue;
  $('follow').textContent=c.previous;
  $('follow').href='index.html?story=ranks#'+lang;
  $('newer').hidden=false;
  $('newer').textContent='07 · '+topic('profitPairs',lang).name+' →';
  $('newer').href='index.html?story=pairs#'+lang;
  drawLists($('comparison'),list,lang,true,({slots,count,sh},link)=>{
    $('headline').replaceChildren(...c.headline(count).map(part=>element('span',part)));
    $('intro').textContent=c.deck(list.year,slots,...sh);
    for(const id of ['issue-link','headline'])$(id).href=link;
  });
}

function rankStory() {
  const c=captions[lang];
  $('section').textContent=c.area;
  $('issue-link').textContent=c.issue;
  $('headline').replaceChildren(...c.headline.map(part=>element('span',part)));
  $('intro').textContent=c.deck;
  $('comparison').className='rank-cover';
  $('follow').textContent=c.previous;
  $('follow').href='index.html?story=gross#'+lang;
  $('newer').hidden=true;
  for(const id of ['issue-link','headline'])$(id).href=rankStudy(rank,lang);
  drawRanks($('comparison'),rank,lang,(change,focus)=>{
    Object.assign(rank,change);
    const active=new URL(location.href);
    syncRanks(active.searchParams,rank,true);
    history.replaceState(null,'',active);
    rankStory();
    $('comparison').querySelector(focus).focus({preventScroll:true});
  });
}

function profitStory() {
  const cover=profitCopy[lang],base=summary(profit).dataset.estimates.total;
  $('section').textContent=cover.market+(profit.sample==='development'?' · '+cover.development:'');
  $('issue-link').textContent=cover.issue;
  $('headline').replaceChildren(...cover.headline.map(part=>element('span',part)));
  $('intro').textContent=cover.headlineResult(base.n,number(lang,base.total,false,2),number(lang,base.main,false,2));
  $('comparison').className='profit-chart';
  $('follow').textContent=cover.previous;
  $('follow').href='index.html?story=inventory#'+lang;
  $('newer').hidden=false;
  $('newer').textContent=topic('business',lang).name+' →';
  $('newer').href=topic('business',lang).href;
  for(const id of ['issue-link','headline'])$(id).href=openStudy(profit,lang);
  drawProfit($('comparison'),profit,lang,test=>{
    profit.test=test;
    const active=new URL(location.href);
    active.searchParams.set('story','gross');
    syncProfit(active.searchParams,profit);
    history.replaceState(null,'',active);
    profitStory();
  },true);
}

function cashStory() {
  const {series,title,deck,caption,labels,firms}=t.accounts;
  $('cash-series').textContent=series;
  $('cash-title').textContent=title;
  $('cash-title').href=cashLink('lenovo',2023,lang);
  $('cash-deck').textContent=deck;
  $('cash-links').setAttribute('aria-label',firms);
  $('cash-links').replaceChildren(...names.map(id=>{
    const a=element('a',issuerName(id,lang)+' →');
    a.href=cashLink(id,companyYear[id],lang);
    return a;
  }));
  $('cash-caption').textContent=caption;
  $('cash-test').textContent=t.accounts.forecast;
  $('cash-test').href='cash-forecast.html?market=US&sample=additional&test=extra#'+lang;
  const {amounts,unit}=annual('lenovo',2023);
  const changes=[...amounts.slice(1,4),signedTotal(amounts)];
  const range=Math.max(...changes.map(Math.abs));
  $('cash-adjustments').replaceChildren(...changes.map((value,i)=>{
    const row=element('div'),axis=element('span'),bar=element('i');
    axis.setAttribute('aria-hidden','true');
    bar.className=value<0?'out':'in';
    bar.style.width=Math.abs(value)*50/range+'%';
    axis.append(bar);
    row.append(element('span',labels[i]),axis,element('b',formatAmount(value,unit,lang,false,true)));
    return row;
  }));
}

function growthStory() {
  $('newer').hidden=false;
  $('newer').textContent=editions[lang].latest;
  $('newer').href=topic('inventory',lang).href;
  $('section').textContent=t.section;
  $('issue-link').textContent=t.feature;
  $('headline').replaceChildren(...t.headline.map(part=>element('span',part)));
  $('intro').textContent=t.intro(slower('CN'),slower('US'));
  chart();
}

function frontPage() {
  cashStory();
  if(earlier)growthStory();
  else if(inventoryCover)inventoryStory();
  else if(profitCover)profitStory();
  else if(isRankCover(params))rankStory();
  else if(previousList(params))selectionStory();
  else if(isPairs(params))cashPairs($('comparison'),pairs,lang);
  else lossCover($('comparison'),loss,lang);
  $('notes').setAttribute('aria-label',t.notes);
  $('notes').replaceChildren(...stories(lang,decadeData[0].summary,earlier?'growth':inventoryCover?'inventory':'gross').map(story=>{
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
  document.querySelector('header .brand').textContent=t.brand;
  document.title=t.brand+' · '+(libraryView?t.library:t.title);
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
  $('cash-story').remove();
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
