import {el,choices} from './growth-plot.mjs';
import {topic} from './library.mjs';
import {jump,inspect} from './business-mix-model.mjs';
import {choose,sync,summary,number,limits} from './gross-model.mjs';
import {copy} from './gross-copy.mjs';
import {plot} from './gross-plot.mjs';
import * as impact from './gross-impact.mjs';

const $=id=>document.getElementById(id);
const state=choose(new URLSearchParams(location.search));
let lang,t;
const fmt=(x,sign=false,places)=>number(lang,x,sign,places);
const write=(id,text)=>{$(id).textContent=text};

function fill(id,labels,items){
  const header=el('thead'),body=el('tbody'),row=el('tr');
  for(const name of labels)row.append(Object.assign(el('th',name),{scope:'col'}));
  header.append(row);
  for(const values of items){
    const line=el('tr');
    values.forEach((value,i)=>{
      const cell=el(i?'td':'th',value);
      if(!i)cell.scope='row';
      else cell.dataset.label=labels[i];
      line.append(cell);
    });
    body.append(line);
  }
  $(id).replaceChildren(header,body);
}

function change(params) {
  Object.assign(state,params);
  const url=new URL(location.href);
  sync(url.searchParams,state);
  history.replaceState(null,'',url);
  if('sample' in params){
    render();
    $('group').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  } else result();
}

function result(){
  const {selected:s}=summary(state);
  plot($('results'),state,lang,test=>change({test}));
  const [name,meaning]=t.tests[state.test];
  write('test-name',name+' · '+t.count(s.n));
  write('explain',meaning);
  $('errors').replaceChildren(el('dt',t.all),el('dd',fmt(s.total)+' '+t.unit),
    el('dt',t.only),el('dd',fmt(s.main)+' '+t.unit));
  const bar=el('div',undefined,'division');
  bar.setAttribute('aria-hidden','true');
  const list=el('div',undefined,'totals');
  const labels=[t.only,t.both,t.all];
  for(const i of [2,1,0]){
    const count=s.counts[i];
    const part=el('span',undefined,['main','tie','all'][i]);
    part.style.width=count/s.n*100+'%';
    bar.append(part);
    list.append(el('span',labels[i]+' '+count));
  }
  $('wins').setAttribute('aria-label',t.who);
  $('wins').replaceChildren(bar,list);
  write('median',t.median(fmt(s.median,true)));
}

function context(data){
  const x=data.estimates, peers=x.industry;
  const y=impact[state.sample];
  write('impact-title',t.impactTitle);
  write('impact',t.impact(y.n,y.large,fmt(y.share,false,1)));
  write('parts',t.parts(y.n,y.n-y.large,fmt(y.first,true),fmt(y.rest,true),fmt(x.total.gain,true)));
  $('shares').replaceChildren(...[100*y.large/y.n,y.share].map((v,i)=>{
    const row=el('div'),track=el('span'),bar=el('i');
    bar.style.width=v+'%';
    track.setAttribute('aria-hidden','true');
    track.append(bar);
    row.append(el('span',t.labels[i]),track,el('b',fmt(v,false,1)+'%'));
    return row;
  }));
  write('wins-title',t.winsTitle);
  write('level',t.level(x.total.counts[2],x.total.counts[0]));
  $('ranks-count').hidden=!peers.rank;
  write('ranks-count',peers.rank?t.rankCount(peers.eligible,y.same_rank,peers.rank.counts[2],peers.rank.counts[0]):'');
  fill('signs',t.head,[x.positive,null,x.negative].map((row,i)=>[
    t.signs[i],x.signs[i],...(row?[fmt(row.total),fmt(row.main),fmt(row.gain,true)]:['—','—','—'])
  ]));
  const {groups,low,high}=x.omit;
  write('omissions',t.omit(groups,fmt(low,true),fmt(high,true))+' '+(low<0&&high>0?t.crosses:t.stable));
  write('eligible',t.peers(peers.eligible,peers.groups,peers.missing));
  const r=peers.rank;
  write('within',r?t.rankResults(fmt(r.total),fmt(r.main),fmt(r.gain,true),fmt(peers.equal_weight,true)):t.tooFew);
  write('archive',t.trail(x.total.n,data.n));
  fill('losses',t.flow,limits(data).map(row=>[t.reasons[row.key],row.excluded,row.left]));
  const {registration,receipts,external}=data.checks;
  write('checks',t.checks(registration,receipts,external,x.strict.n));
}

function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  write('switch',lang==='zh'?'English':'中文');
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const k of ['rubric','title','metrics','score','caption','idea','gains','caseTitle','reveal','ranks',
    'industries','rankNote','sampleTitle','limits','limitation','methods'])write(k,t[k]);
  const {dataset:data}=summary(state),base=data.estimates.total;
  write('answer',t[state.sample]+' · '+t.standfirst(base.n,fmt(base.total),fmt(base.main)));
  write('chart',t.measure);
  write('scope',t.scopes[state.sample](data.n));
  $('group').replaceChildren(choices(['evaluation','development'].map(k=>[k,t[k]]),state.sample,t.sample,sample=>change({sample})));
  write('signs-note',t.signsNote);
  const prior=inspect(0,2024),later=inspect(2,2025);
  write('example',t.example(fmt(prior.total.ratio,false,2),fmt(prior.main.ratio,false,2)));
  write('outcome',t.outcome(fmt(later.total.ratio,false,2),fmt(prior.other.ratio)));
  write('exception',t.excluded);
  write('case-link',t.caseLink);
  $('case-link').href=jump(0,2024,lang,'assets');
  $('methods').href=topic('grossMethods',lang).href;
  const nav=document.querySelector('.pages');
  nav.setAttribute('aria-label',t.more);
  nav.replaceChildren(...['business','korea','cashForecast','investing','overview'].map(key=>{
    const page=topic(key,lang);
    return Object.assign(el('a',page.name+' →'),{href:page.href});
  }));
  result();
  context(data);
}

window.addEventListener('hashchange',render);
render();
