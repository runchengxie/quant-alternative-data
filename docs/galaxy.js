import {Vector3, Euler} from './vendor/three-math.js';
import {nodes, active, adjacent} from './galaxy-model.mjs';

const copy = {
  en:{
    title:'Industry galaxy', badge:'Synthetic demo · 24 firms',
    back:'← 03　Public disclosures', home:'01　Research atlas', reset:'Reset',
    lead:'Choose a firm to trace its suppliers and customers. Move through three periods to see contracts start and end.',
    period:'Period', select:'Explore a fictional firm', minus:'Zoom out', plus:'Zoom in',
    groups:['Materials','Tools','Wafers','Packaging'],
    roles:['Cluster hub','Firm'], from:'Supplier', to:'Customer', count:'Direct links',
    empty:'No active links in this period.', plot:'Illustrative semiconductor network',
    help:'Drag or use the arrow keys on the map to rotate in 3D. Use + and − to zoom. The menu and relationship list work with a keyboard.',
    scope:'All companies, contracts and periods are fictional. Arrows point to customers. Larger nodes mark hubs. Distance and size do not measure exposure or market value.'
  },
  zh:{
    title:'产业星系', badge:'合成演示 · 24 家虚构公司',
    back:'← 03　查看真实披露', home:'01　研究首页', reset:'重置',
    lead:'选一家公司，查看它的供应商和客户。拖动时间轴，观察哪些合同生效或到期。',
    period:'模拟时期', select:'选择虚构公司', minus:'缩小', plus:'放大',
    groups:['材料','设备','晶圆','封装'], roles:['中心企业','企业'],
    from:'供应商', to:'客户', count:'直接关系数', empty:'本期没有生效的关系。', plot:'半导体产业关系示意图',
    help:'在三维模式下拖动图谱，或聚焦后用方向键旋转。用加减按钮缩放。也可以用键盘操作公司菜单和关系列表。',
    scope:'公司、合同和时期均为虚构。箭头指向客户，大节点表示各组的中心企业。距离和大小不代表业务敞口或市值。'
  }
};
const $ = id => document.getElementById(id);
const colors = ['#69e2cb','#ffbf7b','#98bdff','#df9cec'];
const anchors = [[-162,-117,60],[160,-116,-85],[-156,113,-55],[157,114,74]];
let selected='F0', space=true, yaw=0, pitch=0, zoom=1, drag=null;
let t;
const step = () => Number($('step').value);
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
  const {index,group}=node;
  const angle=index*2*Math.PI/5 + [0.3,0.45,0.53,1.05][group];
  const v=new Vector3(...anchors[group]);
  if (index) v.add(new Vector3(111*Math.cos(angle),86*Math.sin(angle),55*Math.sin(2*angle)));
  if (space) v.applyEuler(rotation);
  const k=zoom*(space ? 950/(950-v.z) : 1);
  return {...node,x:v.x*k,y:v.y*k,z:space?v.z:0,r:(index?8:16)*k};
}
function draw() {
  const rotation=new Euler(pitch,yaw,0,'YXZ');
  const points=nodes.map(node=>position(node,rotation)).sort((a,b)=>a.z-b.z);
  const lookup=new Map(points.map(p=>[p.id,p]));
  const world=$('world');
  world.replaceChildren();
  const connected=new Set(adjacent(selected,step()).map(n=>n.id));
  for (const p of points.filter(p=>p.index===0)) {
    element(world,'ellipse',{cx:p.x,cy:p.y,rx:145*zoom,ry:110*zoom,
      fill:'url(#halo'+p.group+')'});
  }
  for (const [from,to] of active(step())) {
    const a=lookup.get(from), b=lookup.get(to);
    const lit=from===selected || to===selected;
    const dx=b.x-a.x, dy=b.y-a.y, length=Math.hypot(dx,dy);
    if (length<a.r+b.r+12) continue;
    const line=element(world,'g',{transform:'translate('+a.x+' '+a.y+') rotate('+Math.atan2(dy,dx)*180/Math.PI+')',
      opacity:lit?1:0.38});
    const end=length-b.r-5;
    const ink=lit?'#fbf5cd':'#8daecf';
    element(line,'line',{x1:a.r+3,x2:end,stroke:ink,'stroke-width':lit?2.2:1.2});
    element(line,'path',{d:'M'+end+' 0 l-10 -4 v8 Z',fill:ink});
  }
  for (const p of points) {
    const hit=p.id===selected, color=colors[p.group];
    const group=element(world,'g',{'data-id':p.id,transform:'translate('+p.x+' '+p.y+')'});
    element(group,'title',{}).textContent=t.groups[p.group]+' '+p.id;
    element(group,'circle',{r:p.r*3,fill:'url(#glow)',opacity:hit?1:0.42,'pointer-events':'none'});
    if (hit) element(group,'circle',{r:p.r+8,fill:'none',stroke:'#fff','stroke-width':2});
    element(group,'circle',{r:Math.max(17,p.r),fill:'transparent'});
    element(group,'circle',{r:p.r,fill:color,opacity:hit||connected.has(p.id)||!p.index?1:0.66});
    if (hit || !p.index || connected.has(p.id)) {
      element(group,'text',{y:-p.r-13,'text-anchor':'middle'}).textContent=
        p.index ? p.id : t.groups[p.group]+' '+p.id;
    }
  }
}
function details() {
  const firm=nodes.find(n=>n.id===selected), links=adjacent(selected,step());
  $('company').value=selected;
  $('epoch').value='T'+step();
  $('step').setAttribute('aria-valuetext','T'+step());
  $('name').textContent=t.groups[firm.group]+' · '+selected;
  $('description').textContent=links.length?t.roles[Number(firm.index!==0)]:t.empty;
  $('count').textContent=t.count+' · '+links.length;
  $('neighbors').replaceChildren(...links.map(link=>{
    const b=document.createElement('button');
    b.textContent=(link.upstream?t.from:t.to)+' · '+link.id;
    b.onclick=()=>{choose(link.id);$('company').focus({preventScroll:true})};
    return b;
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
  const lang=location.hash==='#zh'?'zh':'en';
  t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  for (const key of ['back','home','title','badge','lead','reset','select','period','help','scope']) {
    $(key).textContent=t[key];
  }
  for (const key of ['minus','plus','plot']) $(key).setAttribute('aria-label',t[key]);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  $('back').href='industry.html#'+lang;
  $('home').href='index.html#'+lang;
  $('company').replaceChildren(...nodes.map(n=>new Option(t.groups[n.group]+' · '+n.id,n.id)));
  details();
}
$('company').onchange=e=>choose(e.target.value);
$('step').oninput=details;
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
