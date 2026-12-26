import {compare} from './disclosure-changes.mjs';
import {player} from './playback.mjs';
import {Vector3, Euler} from './vendor/three-math.js';
import * as chips from './galaxy-model.mjs';
import {sectors, network} from './sector-reports.mjs';

const copy = {
  en:{
    first:'First in sample',returned:'Seen again',continued:'Both years',unpaired:'No comparable baseline',
    missingReport:'Report missing',unlisted:'Not in this selection',prior:'Prior links to check',limit:'A missing link does not prove customer loss.',
    play:'▶ Play',pause:'Ⅱ Pause',again:'↻ Replay',scrub:'Drag to select a fiscal year',
    title:'Supply networks',topic:'Industry',chip:'Semiconductors',categories:['Disclosing supplier','Named customer'],missing:'No sample',coverage:'Issuers covered',gap:'No sample for',multi:'FY2022–{end} · selected disclosures',note:'Selected customer lists. A missing name does not establish a lost customer. Names may refer to brands, groups or institutions. A link does not establish order size, current supply or a specific legal entity. Independent review pending.', back:'← 03　Case notes',home:'01　Research',reset:'Reset',
    lead:'Follow arrows from supplier to customer. Select a name to open the annual report pages behind each link.',
    documents:'reports selected', received:'Retrieved', provenance:'Source details', period:'Fiscal year', all:'All years', select:'Organization', minus:'Zoom out',plus:'Zoom in',
    groups:['Materials','Equipment','Chipmakers','Design & packaging'],
    from:'Supplier',to:'Customer',count:'Connections',plot:'Reported supply relationships',
    firms:'names',edges:'links', revenue:'FY2023–24 revenue ↗',issuer:'Reported by ',page:'p. ',empty:'No record in this selection.',
    help:'Drag or use arrow keys to rotate in 3D. Use the company menu and the linked report pages for keyboard navigation.',
    scope:'14 annual reports from five issuers. The FY2025 selection includes only KFMI’s disclosure about TSMC. Missing links do not imply a lost customer. Names follow the reports and may refer to groups. Dates refer to reporting years, not contract terms. Independent review pending.'
  },
  zh:{
    first:'样本内首次出现',returned:'再次出现',continued:'连续两年列名',unpaired:'上年无可比样本',
    missingReport:'本年缺报告',unlisted:'本年选例未列',prior:'回查上年关系',limit:'未列名不能证明客户流失。',
    play:'▶ 播放',pause:'Ⅱ 暂停',again:'↻ 重播',scrub:'拖动选择财年',
    title:'产业供应关系',topic:'行业',chip:'半导体',categories:['披露方','年报列名客户'],missing:'暂无样本',coverage:'已覆盖披露方',gap:'暂缺样本',multi:'2022 至 20{end} 财年选例',note:'按财年选取部分客户。名单变化不能证明客户新增或流失。名称可能指品牌、集团或机构。连线不能证明订单金额、当前供货状态或签约主体。尚待独立复核。',back:'← 03　案例解读',home:'01　研究首页',reset:'重置',
    lead:'箭头从供应商指向客户。点击名称，查看每条关系对应的年报和原文页码。',
    documents:'份年报入选',received:'取得时间',provenance:'原件记录',period:'财年',all:'全部年份',select:'选择主体',minus:'缩小',plus:'放大',
    groups:['材料','设备','芯片制造','设计与封测'],
    from:'供应商',to:'客户',count:'直接关系',plot:'年报披露的供货关系',
    firms:'个主体',edges:'条关系',revenue:'查看 2023、2024 年营收 ↗',issuer:'披露方 · ',page:'第 ',empty:'本次筛选没有相关记录。',
    help:'在三维模式下拖动或用方向键旋转。也可以用键盘选择公司，再打开对应的年报。',
    scope:'选取 5 家披露方的 14 份年报。2025 财年目前只收录了江丰电子对台积电的一条披露。没有连线不能推断客户流失。名称沿用报告口径，可能指集团。年份为财年，不能推断合同期限。尚待独立复核。'
  }
};
const $ = id => document.getElementById(id);
const colors = ['#69e2cb','#ffbf7b','#98bdff','#df9cec'];
const catalog=[{id:'chips',view:chips},...sectors.map(s=>({...s,view:network(s)}))];
let sector=catalog.find(s=>s.id===new URLSearchParams(location.search).get('sector'))||catalog[0];
let nodes, reports, byId;
const active=year=>sector.view.active(year);
const adjacent=(id,year)=>active(year).filter(([a,b])=>a===id||b===id)
  .map(([a,b,sources])=>({id:a===id?b:a,upstream:b===id,sources}));
let lang;
const label=id=>byId.get(id)[lang];
let selected='tsmc', space=true, yaw=0, pitch=0, zoom=1, drag=null;
let t;
const years=[0,2022,2023,2024,2025];
let year=Number(new URLSearchParams(location.search).get('year'));
function syncFilters() {
  const url=new URL(location.href);
  url.searchParams.set('sector',sector.id);
  if (year) url.searchParams.set('year',year);
  else url.searchParams.delete('year');
  history.replaceState(null,'',url);
}
const frames=()=>years.filter(y=>y && active(y).length);
const scrub=$('scrub');
function playbackStatus(running) {
  $('play').textContent=running?t.pause:year===frames().at(-1)?t.again:t.play;
}
function showYear(value) {
  const changed=year!==value;
  year=value;
  syncFilters();
  updateTrack();
  details();
  if (changed && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    $('world').animate([{opacity:0.45},{opacity:1}],{duration:330,easing:'ease-out'});
  }
}
const playback=player({frames,current:()=>year,show:showYear,status:playbackStatus});
function updateTrack() {
  const stops=[0,...frames()];
  scrub.max=stops.length-1;
  scrub.value=stops.indexOf(year);
  scrub.setAttribute('aria-valuetext',year||t.all);
  $('frame').value=year||t.all;
  for (const [index,item] of [...$('timeline').children].entries()) {
    item.setAttribute('aria-pressed',String(years[index]===year));
  }
}
$('play').onclick=playback.toggle;
scrub.onpointerdown=playback.pause;
scrub.oninput=()=>playback.seek([0,...frames()][Number(scrub.value)]);
document.addEventListener('visibilitychange',()=>{ if (document.hidden) playback.pause(); });
window.addEventListener('pagehide',playback.pause);
document.querySelector('.workspace').addEventListener('pointerdown',playback.pause);
document.querySelector('.workspace').addEventListener('focusin',playback.pause);
function timeline() {
  const bar=$('timeline');
  bar.setAttribute('aria-label',t.period);
  bar.replaceChildren(...years.map(y=>{
    const button=document.createElement('button'), summary=document.createElement('small');
    const count=active(y).length;
    button.textContent=y||t.all;
    button.disabled=!count;
    button.setAttribute('aria-pressed',String(y===year));
    summary.textContent=count?count+' '+t.edges:t.missing;
    button.append(summary);
    button.onclick=()=>playback.seek(y);
    return button;
  }));
}
const clamp = (n,limit) => Math.max(-limit,Math.min(limit,n));
function element(parent,tag,attributes) {
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for (const [key,value] of Object.entries(attributes)) node.setAttribute(key,value);
  parent.append(node);
  return node;
}
let seed=20261225;
function random() {
  seed=(Math.imul(1664525,seed)+1013904223)>>>0;
  return seed/4294967296;
}
for (const [i,color] of colors.entries()) {
  const halo=element($('plot').querySelector('defs'),'radialGradient',{id:'halo'+i});
  element(halo,'stop',{'stop-color':color,'stop-opacity':0.19});
  element(halo,'stop',{offset:1,'stop-color':color,'stop-opacity':0});
}
for (let i=1;i<=980;i++) {
  const x=(random()-0.5)*740, y=(random()-0.5)*570;
  element($('stars'),'circle',{cx:x,cy:y,r:i%9===0?1.3:0.65,fill:'#b2ddff',opacity:0.14+(i%7)/16});
}

function position(node,rotation) {
  const v=new Vector3(node.x,node.y,node.z);
  if (space) v.applyEuler(rotation);
  const k=zoom*(space ? 950/(950-v.z) : 1);
  return {...node,x:v.x*k,y:v.y*k,z:space?v.z:0,r:(node.id===selected?15:9)*k};
}
let changes;
function comparison() {
  changes=compare(sector.view,year);
  $('delta').hidden=!changes;
  $('prior').open=false;
  $('past').replaceChildren();
  if (!changes) return;
  const {status,absent}=changes;
  const counts=[...status.values(),...absent.map(r=>r.kind)];
  $('changes').textContent=(year-1)+' → '+year;
  for (const kind of ['continued','first','returned','unpaired','unlisted','missingReport']) {
    const count=counts.filter(k=>k===kind).length;
    if (!count) continue;
    const item=document.createElement('span');
    item.dataset.kind=kind;
    item.textContent=t[kind]+' '+count;
    $('changes').append(item);
  }
  $('prior').hidden=!absent.length;
  $('priorTitle').textContent=t.prior+' · '+t.limit;
  for (const {a,b,kind,refs} of absent) {
    const row=document.createElement('div');
    row.textContent=label(a)+' → '+label(b)+' · '+t[kind]+' ';
    for (const r of refs) {
      const source=document.createElement('a');
      source.textContent=label(r.code)+' '+r.year+' · '+t.page+r.page+(lang==='zh'?' 页':'')+' ↗';
      source.href=r.url+'#page='+r.page;
      source.target='_blank';
      source.rel='noopener noreferrer';
      row.append(source);
    }
    $('past').append(row);
  }
}
$('prior').addEventListener('toggle',()=>{ if ($('prior').open) playback.pause(); });
function draw() {
  const rotation=new Euler(pitch,yaw,0,'YXZ');
  const shown=new Set(active(year).flatMap(([a,b])=>[a,b]));
  const points=nodes.filter(n=>shown.has(n.id)).map(node=>position(node,rotation)).sort((a,b)=>a.z-b.z);
  const lookup=new Map(points.map(p=>[p.id,p]));
  const world=$('world');
  world.replaceChildren();
  const connected=new Set(adjacent(selected,year).map(n=>n.id));
  for (const p of points.filter(p=>p.id===selected || connected.has(p.id))) {
    element(world,'ellipse',{cx:p.x,cy:p.y,rx:91*zoom,ry:76*zoom,
      fill:'url(#halo'+p.group+')'});
  }
  for (const [from,to] of active(year)) {
    const a=lookup.get(from), b=lookup.get(to);
    const lit=from===selected || to===selected;
    const dx=b.x-a.x, dy=b.y-a.y, length=Math.hypot(dx,dy);
    if (length<a.r+b.r+12) continue;
    const kind=changes?.status.get(from+'>'+to);
    const highlight=kind==='first'||kind==='returned';
    const line=element(world,'g',{transform:'translate('+a.x+' '+a.y+') rotate('+Math.atan2(dy,dx)*180/Math.PI+')',
      opacity:lit||highlight?1:0.38});
    const end=length-b.r-5;
    if (kind) {
      line.dataset.kind=kind;
      element(line,'title',{}).textContent=label(from)+' → '+label(to)+' · '+t[kind];
    }
    const ink=kind==='first'?'#55f6a5':kind==='returned'?'#e5acff':lit?'#fbf5cd':'#8daecf';
    element(line,'line',{x1:a.r+3,x2:end,stroke:ink,'stroke-width':highlight?3:lit?2.2:1.2,
      'stroke-dasharray':kind==='first'?'9 4':kind==='returned'?'3 4':'none'});
    element(line,'path',{d:'M'+end+' 0 l-10 -4 v8 Z',fill:ink});
  }
  for (const p of points) {
    const hit=p.id===selected, color=colors[p.group];
    const group=element(world,'g',{'data-id':p.id,transform:'translate('+p.x+' '+p.y+')'});
    element(group,'title',{}).textContent=label(p.id);
    element(group,'circle',{r:p.r*3,fill:'url(#glow)',opacity:hit?1:0.42,'pointer-events':'none'});
    if (hit) element(group,'circle',{r:p.r+8,fill:'none',stroke:'#fff','stroke-width':2});
    element(group,'circle',{r:Math.max(17,p.r),fill:'transparent'});
    element(group,'circle',{r:p.r,fill:color,opacity:hit||connected.has(p.id)?1:0.66});
    {
      element(group,'text',{y:-p.r-13,'text-anchor':'middle'}).textContent=
        label(p.id);
    }
  }
}
function details() {
  comparison();
  const edges=active(year), shown=new Set(edges.flatMap(([a,b])=>[a,b]));
  if (!shown.has(selected)) selected=shown.has('tsmc')?'tsmc':edges[0][0];
  const firm=byId.get(selected), links=adjacent(selected,year);
  $('badge').textContent=shown.size+' '+t.firms+' · '+edges.length+' '+t.edges;
  const sample=reports.filter(r=>!year||r.year===year);
  const issuers=[...new Set(reports.map(r=>r.code))];
  const covered=new Set(sample.map(r=>r.code));
  const missing=issuers.filter(id=>!covered.has(id));
  $('sample').textContent=(year||t.all)+' · '+t.coverage+' '+covered.size+'/'+issuers.length+' · '+sample.length+' '+(lang==='en'&&sample.length===1?'report selected':t.documents)+(missing.length?' · '+t.gap+' '+missing.map(label).join(lang==='zh'?'、':', '):'');
  $('provenance').textContent=t.provenance;
  const date=new Intl.DateTimeFormat(lang,{dateStyle:'medium',timeStyle:'medium',timeZone:'UTC'});
  $('receipts').replaceChildren(...sample.map(r=>{
    const row=document.createElement('p'), a=document.createElement('a'), digest=document.createElement('code');
    a.href=r.url+'#page='+r.page;
    a.textContent=label(r.code)+' · '+r.year+' ↗';
    digest.textContent='SHA-256 '+r.sha;
    row.append(a,' · '+t.received+' '+date.format(new Date(r.received))+' UTC',digest);
    return row;
  }));
  $('company').replaceChildren(...nodes.filter(n=>shown.has(n.id)).map(n=>
    new Option(label(n.id)+(/^\d/.test(n.id)?' · '+n.id:''),n.id)));
  $('company').value=selected;
  $('name').textContent=label(selected);
  $('description').textContent=t.groups[firm.group];
  const revenue=$('revenue');
  revenue.hidden=sector.id!=='chips'||!/^\d{6}$/.test(selected);
  revenue.href='coverage.html?code='+selected+'#'+lang;
  revenue.textContent=t.revenue;
  $('count').textContent=t.count+' · '+links.length;
  $('neighbors').replaceChildren(...links.map(link=>{
    const card=document.createElement('div'), b=document.createElement('button');
    b.textContent=(link.upstream?t.from:t.to)+' · '+label(link.id);
    b.onclick=()=>{choose(link.id);$('company').focus({preventScroll:true})};
    card.append(b);
    const caption=document.createElement('small');
    caption.textContent=t.issuer+label(link.sources[0].code);
    if (changes) {
      const key=link.upstream?link.id+'>'+selected:selected+'>'+link.id;
      caption.textContent+=' · '+t[changes.status.get(key)];
    }
    card.append(caption);
    for (const report of link.sources) {
      const a=document.createElement('a');
      a.href=report.url+'#page='+report.page;
      a.target='_blank'; a.rel='noopener noreferrer';
      a.textContent=report.year+' · '+t.page+report.page+(lang==='zh'?' 页':'')+' ↗';
      a.title=label(report.code)+' · '+report.year;
      a.setAttribute('aria-label',label(report.code)+' '+a.textContent);
      card.append(a);
    }
    return card;
  }));
  draw();
}
function choose(id) {
  selected=id;
  const point=position(nodes.find(n=>n.id===id),new Euler(pitch,yaw,0,'YXZ'));
  if (Math.abs(point.x)>330 || Math.abs(point.y)>238) { yaw=pitch=0; zoom=1; }
  details();
}
function mode(enabled) {
  space=enabled;
  $('space').setAttribute('aria-pressed',String(space));
  $('flat').setAttribute('aria-pressed',String(!space));
  draw();
}
function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t={...copy[lang]};
  ({nodes,reports}=sector.view);
  byId=new Map(nodes.map(n=>[n.id,n]));
  const customerList=sector.id!=='chips';
  if (customerList) { t.groups=t.categories; t.scope=t.note; }
  $('sector').replaceChildren(...catalog.map(s=>new Option(s[lang]||t.chip,s.id)));
  $('sector').value=sector.id;
  if (!years.includes(year)||!active(year).length) { year=0; syncFilters(); }
  timeline();
  scrub.setAttribute('aria-label',t.scrub);
  updateTrack();
  playback.pause();
  $('topic').textContent=t.topic;
  $('context').textContent=t.multi.replace('{end}',String(Math.max(...reports.map(r=>r.year))).slice(-2));
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  for (const key of ['back','home','title','badge','lead','reset','select','help','scope']) {
    $(key).textContent=t[key];
  }
  for (const key of ['minus','plus','plot']) $(key).setAttribute('aria-label',t[key]);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  $('back').href='industry.html#'+lang;
  $('home').href='index.html#'+lang;
  $('legend').replaceChildren(...t.groups.map((name,i)=>{const l=document.createElement('span');l.textContent=name;l.style.color=colors[i];return l}));
  details();
}
$('sector').onchange=()=>{
  sector=catalog.find(s=>s.id===$('sector').value);
  if (!active(year).length) year=0;
  syncFilters();
  selected=sector.id==='chips'?'tsmc':active(year)[0][0];
  yaw=pitch=0; zoom=1;
  render();
};
$('company').onchange=e=>choose(e.target.value);
$('space').onclick=()=>mode(true);
$('flat').onclick=()=>mode(false);
$('reset').onclick=()=>{yaw=pitch=0;zoom=1;draw()};
$('plus').onclick=()=>{zoom=Math.min(1.65,zoom+0.15);draw()};
$('minus').onclick=()=>{zoom=Math.max(0.65,zoom-0.15);draw()};
const plot=$('plot');
plot.onkeydown=e=>{
  if (!space || !['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.key)) return;
  e.preventDefault();
  yaw+=0.12*((e.key==='ArrowRight')-(e.key==='ArrowLeft'));
  pitch=clamp(pitch+0.12*((e.key==='ArrowDown')-(e.key==='ArrowUp')),1.3);
  draw();
};
plot.onpointerdown=e=>{
  if (!e.isPrimary || e.button!==0) return;
  plot.setPointerCapture(e.pointerId);
  drag={id:e.target.closest('[data-id]')?.dataset.id,x:e.clientX,y:e.clientY,yaw,pitch,moved:false};
};
plot.onpointermove=e=>{
  if (!drag || !e.isPrimary) return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if (Math.hypot(dx,dy)<5 && !drag.moved) return;
  drag.moved=true;
  if (!space) return;
  yaw=drag.yaw+dx/140;
  pitch=clamp(drag.pitch-dy/140,1.3);
  draw();
};
plot.onpointerup=e=>{
  if (!e.isPrimary) return;
  if (drag?.id && !drag.moved) choose(drag.id);
  drag=null;
};
plot.onpointercancel=()=>{drag=null};
window.onhashchange=render;
render();
