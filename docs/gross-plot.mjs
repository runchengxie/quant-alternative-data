import {el} from './growth-plot.mjs';
import {comparisons,number,summary,ticks,openStudy} from './gross-model.mjs';
import {copy} from './gross-copy.mjs';

export function plot(root,state,lang,select,cover=false) {
  const {dataset,selected}=summary(state), t=copy[lang], limit=ticks();
  const measured=el('div',undefined,'profit-caption');
  const title=el('b',cover?t.measure:t.scale);
  if(cover)title.id='measure';
  measured.append(title,el('span',cover?t.scale:t.count(selected.n)));
  const ends=el('div',undefined,'profit-ends');
  ends.append(el('span','← '+t.lower),el('span',t.higher+' →'));
  const scale=el('div',undefined,'profit-scale');
  scale.setAttribute('aria-hidden','true');
  for(const v of [-limit,0,limit])scale.append(el('span',number(lang,v,true,v===0?0:Math.max(1,1-Math.floor(Math.log10(limit))))));
  const chart=el('div',undefined,'profit-plot');
  chart.append(measured,ends,scale);
  for(const id of comparisons) {
    const point=dataset.estimates[id],v=point.gain;
    const name=t.tests[id][0], value=number(lang,v,true);
    const b=el('button',undefined,'profit-row');
    b.type='button';
    b.dataset.test=id;
    b.setAttribute('aria-pressed',String(state.test===id));
    b.setAttribute('aria-label',[name,t.count(point.n),value+' '+t.pp,v===0?t.both:v<0?t.lower:t.higher].join(' · '));
    const track=el('span',undefined,'profit-track'),mark=el('i');
    track.setAttribute('aria-hidden','true');
    mark.className=v<0?'left':'right';
    mark.style.width=50*Math.abs(v)/limit+'%';
    track.append(mark);
    const label=el('span',name);
    label.append(el('small',t.count(point.n)));
    b.append(label,track,el('b',value));
    b.onclick=()=>{
      select(id);
      root.querySelector('[data-test="'+id+'"]')?.focus({preventScroll:true});
    };
    chart.append(b);
  }
  const foot=el('figcaption',undefined,'profit-key');
  foot.append(el('span',cover?t.tests[state.test][1]:t.choose));
  if(cover){
    const read=el('a',t.read);
    read.href=openStudy(state,lang);
    foot.append(read);
  }
  root.replaceChildren(chart,foot);
}
