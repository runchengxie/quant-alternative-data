import {format, growthScale, markets, observations} from './growth-model.mjs';

export const chartLabels={
  en:{
    measure:'Sales growth the following year',market:'Select a market',CN:'China A',US:'US sample',
    high:'Higher R&D score',low:'Lower score',average:'Mean',mean:'Five-year mean',
    period:y=>y?'FY'+y+' → '+(y+1):'Five-year mean',
    instruction:'Select a base year. Each bar shows the group median. The mean weights all five years equally.',
    detail:y=>y?'See the FY'+y+' comparison →':'How the test works →'
  },
  zh:{
    measure:'次年收入增速',market:'选择市场',CN:'沪深 A 股',US:'美股样本',
    high:'研发指标较高',low:'较低',average:'均值',mean:'五年均值',
    period:y=>y?y+' → '+(y+1)+' 年':'五年均值',
    instruction:'点选基准财年。每根柱表示组内中位数，五年均值按年等权。',
    detail:y=>y?'读 '+y+' 财年对照 →':'查看分组和估值 →'
  }
};

export function el(tag,content,cls) {
  const e=document.createElement(tag);
  if(content!==undefined) e.textContent=content;
  if(cls) e.className=cls;
  return e;
}

export function choices(items,selected,label,change) {
  const group=el('div',undefined,'choices');
  group.setAttribute('role','group');
  group.setAttribute('aria-label',label);
  for(const [id,name] of items) {
    const b=el('button',name);
    b.type='button';
    b.setAttribute('aria-pressed',String(id===selected));
    b.onclick=()=>change(id);
    group.append(b);
  }
  return group;
}

// Both markets keep the same scale. A negative median extends below the zero line.
export function drawGrowth(root,state,lang,update,href) {
  const {market,year}=state, t=chartLabels[lang], fmt=format(lang);
  const rows=observations(market), scale=growthScale();
  const change=(key,value,i)=>{
    update({...state,[key]:value});
    root.querySelectorAll(key==='market'?'.choices button':'.periods button')[i]?.focus({preventScroll:true});
  };
  const heading=el('div',undefined,'figure-top'), title=el('h2',t.measure);
  title.id='measure';
  heading.append(title,choices(markets.map(m=>[m,t[m]]),market,t.market,
    id=>change('market',id,markets.indexOf(id))));
  const legend=el('div',undefined,'growth-legend');
  legend.setAttribute('aria-live','polite');
  legend.append(el('strong',t.period(year)));
  const active=rows.find(r=>r.year===year);
  for(const side of ['high','low']) {
    const label=el('span',t[side],side);
    label.append(el('b',fmt.rate(active.groups[side])));
    legend.append(label);
  }
  const plot=el('div',undefined,'growth-plot'), grid=el('div',undefined,'ygrid');
  grid.setAttribute('aria-hidden','true');
  for(const v of scale.ticks) {
    const tick=el('span',undefined,v===0?'zero':'');
    tick.style.bottom=scale.bottom(v)+'%';
    tick.append(el('b',v+'%'));
    grid.append(tick);
  }
  const periods=el('div',undefined,'periods');
  periods.setAttribute('role','group');
  periods.setAttribute('aria-label',t[market]+' · '+t.measure);
  rows.forEach(({year:y,groups},i)=>{
    const b=el('button'), pair=el('span',undefined,'pair');
    b.type='button';
    b.setAttribute('aria-label',[t.period(y),...['high','low'].map(s=>t[s]+' '+fmt.rate(groups[s]))].join(', '));
    b.setAttribute('aria-pressed',String(y===year));
    pair.setAttribute('aria-hidden','true');
    for(const side of ['high','low']) {
      const value=groups[side],bar=el('i',undefined,side);
      if(!Number.isFinite(value)) {
        bar.textContent='—';
        bar.classList.add('absent');
      } else {
        bar.style.bottom=scale.bottom(Math.min(value*100,0))+'%';
        bar.style.height=Math.abs(value*100)*100/(scale.max-scale.min)+'%';
      }
      pair.append(bar);
    }
    b.append(pair,el('span',y??t.average,'year'));
    b.onclick=()=>change('year',y,i);
    b.onkeydown=e=>{
      const index={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:rows.length-1}[e.key];
      if(index===undefined) return;
      e.preventDefault();
      if(rows[index]) change('year',rows[index].year,index);
    };
    periods.append(b);
  });
  plot.append(grid,periods);
  const caption=el('figcaption');
  caption.append(el('span',t.instruction));
  if(href) {
    const link=el('a',t.detail(year));
    link.href=href;
    caption.append(link);
  }
  root.replaceChildren(heading,legend,plot,caption);
}
