import {Euler,Vector3} from './vendor/three-math.js';
import {mapLink} from './library.mjs';

function shape(parent,tag,props) {
  const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for (const [key,value] of Object.entries(props)) el.setAttribute(key,value);
  parent.append(el);
  return el;
}

// The dotted sphere is a graticule. Only the bright nodes and edges represent disclosures.
export function grid(parent) {
  shape(parent,'circle',{r:182,fill:'url(#ocean)',stroke:'#83d6e1','stroke-opacity':0.34});
  const rot=new Euler(-.34,.2,-.35);
  const dots=['','',''];
  for(let i=1;i<52;i++) {
    const lat=i*Math.PI/52, count=Math.round(104*Math.sin(lat));
    for(let j=0;j<count;j++) {
      const lon=j*2*Math.PI/count;
      const v=new Vector3(Math.cos(lon)*Math.sin(lat),Math.cos(lat),Math.sin(lon)*Math.sin(lat)).applyEuler(rot);
      const batch=v.z<0?0:v.z<.5?1:2;
      dots[batch]+='M'+(v.x*182).toFixed(1)+' '+(v.y*182).toFixed(1)+'h.01';
    }
  }
  dots.forEach((d,i)=>shape(parent,'path',{d,stroke:'#95dfdc','stroke-width':i===1?1.9:1.4,
    'stroke-opacity':[.1,.4,.28][i],'stroke-linecap':'round'}));
  for (const [rx,ry,angle,opacity] of [[278,69,-22,.41],[245,97,36,.24],[210,102,-58,.22],[201,200,0,.21]]) {
    shape(parent,'ellipse',{rx,ry,transform:'rotate('+angle+')',fill:'none',stroke:'#84e1da',
      'stroke-width':.9,'stroke-opacity':opacity,'stroke-dasharray':angle?'none':'2 6'});
  }
  for(const a of [-.5,.42,1.14,2.75,3.42,4.32]) {
    const x=Math.cos(a)*278,y=Math.sin(a)*69;
    shape(parent,'circle',{cx:x,cy:y,r:2,transform:'rotate(-22)',fill:'#98dcd2',opacity:.76});
  }
}

export function projection(industry, yaw, pitch) {
  const rotation=new Euler(pitch,yaw,0,'YXZ');
  const edges=industry.view.active(0), nodes=industry.view.nodes;
  const scale=172/Math.max(...nodes.map(n=>Math.hypot(n.x,n.y)));
  const points=nodes.map((n,i)=>{
    const x=n.x*scale,y=n.y*scale;
    // Keep reports comfortably inside the silhouette even after rotation.
    const z=Math.sqrt(Math.max(0,174**2-x*x-y*y))*(n.z<0||(!n.z&&i%2)?-.66:.76);
    const p=new Vector3(x,y,z).applyEuler(rotation);
    const degree=edges.filter(([a,b])=>a===n.id||b===n.id).length;
    return {...n,x:p.x*1.12,y:p.y,z:p.z,degree, r:3+Math.min(5,degree)*.86};
  });
  return {points,edges};
}

// Preserve named links for keyboard access in the full network. Show only non-overlapping
// labels in the preview, in order of directly reported connections.
export function layout(points,lang,compact) {
  const boxes=[];
  const labels=new Map();
  const font=compact?22:15;
  const ordered=[...points].sort((a,b)=>b.degree-a.degree||b.z-a.z);
  for (const p of ordered) {
    if (labels.size>=(compact?4:6)) break;
    const length=Array.from(p[lang]).reduce((s,c)=>s+(c.charCodeAt(0)>255?1:.59),0);
    const w=length*font+20,h=font+12;
    for (const [dx,dy] of [[p.x>0?14:-14-w,-h/2],[-w/2,-h-13],[-w/2,13],[p.x>0?-14-w:14,-h/2]]) {
      const x=p.x+dx,y=p.y+dy;
      if (x< -302||x+w>302||y< -208||y+h>208) continue;
      if (boxes.some(b=>b.x<x+w+6 && b.x+b.w>x-6 && b.y<y+h+5 && b.y+b.h>y-5)) continue;
      if (points.some(a=>a.x>x-10&&a.x<x+w+10&&a.y>y-10&&a.y<y+h+10)) continue;
      const box={x,y,w,h,font};
      boxes.push(box);
      labels.set(p.id,box);
      break;
    }
  }
  return labels;
}

export function constellation(svg) {
  const subjects=svg.querySelector('#subjects'), links=svg.querySelector('#links');
  const compact=matchMedia('(max-width: 560px)');
  grid(svg.querySelector('#guide'));
  let sector, lang, yaw=0, pitch=0, start, frame;
  function paint() {
    const {points,edges}=projection(sector,yaw,pitch);
    const byId=new Map(points.map(p=>[p.id,p]));
    const labels=layout(points,lang,compact.matches);
    const trails=document.createDocumentFragment(), stars=document.createDocumentFragment();
    for (const [a,b] of edges) {
      const p=byId.get(a),q=byId.get(b);
      const cx=(p.x+q.x)/2+(q.y-p.y)*.17;
      const cy=(p.y+q.y)/2-(q.x-p.x)*.17;
      shape(trails,'path',{d:'M'+p.x+' '+p.y+' Q'+cx+' '+cy+' '+q.x+' '+q.y,
        fill:'none',stroke:'url(#thread)','stroke-width':1.5,opacity:p.z+q.z>0?.95:.67});
    }
    for(const p of [...points].sort((a,b)=>a.z-b.z)) {
      const label=labels.get(p.id), r=p.r;
      const star=shape(stars,'a',{href:mapLink(sector.id,lang,p.id),'aria-label':p[lang],tabindex:label?'0':'-1'});
      shape(star,'title',{}).textContent=p[lang];
      shape(star,'circle',{cx:p.x,cy:p.y,r:r*4,fill:'url(#spark)','pointer-events':'none'});
      shape(star,'circle',{cx:p.x,cy:p.y,r:12,fill:'transparent'});
      shape(star,'circle',{cx:p.x,cy:p.y,r,fill:p.degree>2?'#ffcf88':'#88f2dd',stroke:'#e5fff4','stroke-width':1});
      if (p.degree>2) shape(star,'circle',{cx:p.x,cy:p.y,r:r+4,fill:'none',stroke:'#edca8c','stroke-opacity':.65});
      if (label) {
        const {x,y,w,h,font}=label;
        shape(star,'rect',{x,y,width:w,height:h,rx:6,fill:'#102d3e','fill-opacity':.95,stroke:'#96ddda','stroke-opacity':.28});
        shape(star,'text',{x:x+w/2,y:y+h/2+font*.34,'font-size':font,'text-anchor':'middle',fill:'#e7fffa'}).textContent=p[lang];
      }
    }
    links.replaceChildren(trails);
    subjects.replaceChildren(stars);
  }
  function schedule() {
    if (!frame) frame=requestAnimationFrame(()=>{frame=0;paint()});
  }
  const clamp=a=>Math.max(-1.28,Math.min(a,1.28));
  svg.addEventListener('keydown',e=>{
    if(!e.key.startsWith('Arrow')) return;
    e.preventDefault();
    svg.focus({preventScroll:true});
    yaw+=.15*((e.key==='ArrowRight')-(e.key==='ArrowLeft'));
    pitch=clamp(pitch+.15*((e.key==='ArrowUp')-(e.key==='ArrowDown')));
    schedule();
  });
  svg.onpointerdown=e=>{
    if(e.isPrimary && !e.button) start={x:e.clientX,y:e.clientY,pitch,yaw,drag:false};
  };
  svg.onpointermove=e=>{
    if (!start || !e.isPrimary || !e.buttons) return;
    const dx=e.clientX-start.x, dy=e.clientY-start.y;
    if (!start.drag && Math.hypot(dx,dy)<6) return;
    if (!start.drag) {start.drag=true;svg.setPointerCapture(e.pointerId)}
    yaw=start.yaw+dx/130;
    pitch=clamp(start.pitch-dy/130);
    schedule();
  };
  svg.addEventListener('dragstart',e=>e.preventDefault());
  svg.addEventListener('click',e=>{if(e.detail && start?.drag) e.preventDefault()},true);
  svg.onpointercancel=()=>{start=null};
  compact.addEventListener('change',schedule);
  return (s,locale)=>{
    if (s!==sector) {yaw=0;pitch=0}
    const changed=s!==sector;
    sector=s;lang=locale;
    paint();
    if (changed && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      subjects.animate([{opacity:0},{opacity:1}],{duration:420});
      links.animate([{opacity:0},{opacity:1}],{duration:650});
    }
  };
}
