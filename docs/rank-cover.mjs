import {el,choices} from './growth-plot.mjs';
import {annual,average,format,markets,openStudy,summary} from './rank-model.mjs';

export const captions={
  en:{
    issue:'Investment study 05 ↗',area:'Cash flow / Earnings',headline:['Better forecasts, ','better picks?'],
    deck:'Adding cash flow cut the average error in every year we tested across three markets. Yet in China’s FY2024 sample, the companies it put near the top of each industry ranked slightly lower on profitability a year later.',
    previous:'04 · Which profits carry over? →',more:'Compare the lists →',
    measure:'What changed with cash flow?',market:'Select market',CN:'China A',US:'US',KR:'Korea',
    year:'FY',avg:'Mean',gain:'Error reduction',rank:'Change in selected rank',units:'Percentile points',
    label:(year,n)=>year?'FY'+year+' → '+(year+1):n+'-year mean',
    read:'Choose a year. The red span allows for missing earnings. Right of zero means a better result. We measured profits, not stock returns.',
    fact:(slots,delta)=>delta+' of '+slots+' places switched.',
    share:p=>'The lists differed on '+p+'% of places per year.',
    above:'The new group ranked higher even in the worst case.',
    below:'The new group ranked lower even in the best case.',
    open:'Missing results could change which group came out ahead.'
  },
  zh:{
    issue:'投资研究 05 ↗',area:'经营现金流　/　盈利',headline:['预测更准，','选得更好吗？'],
    deck:'用经营现金流预测次年盈利，三个市场每年的平均误差都缩小了。可按预测挑出各行业靠前的两成公司，2024 财年沪深 A 股样本里，新名单次年的盈利排名反而略低。',
    previous:'04 · 哪种毛利能延续？ →',more:'比较两份名单 →',
    measure:'多看一眼现金流，差多少？',market:'选市场',CN:'沪深 A 股',US:'美股',KR:'韩国',
    year:'财年',avg:'均值',gain:'预测误差缩小',rank:'入选组排名变化',units:'单位为百分点',
    label:(year,n)=>year?year+' → '+(year+1)+' 财年':n+' 年均值',
    read:'点选年份。红线表示补齐缺失盈利后，排名变化的可能范围。零线右侧表示改善。这里比较盈利，未检验股票回报。',
    fact:(slots,delta)=>slots+' 个名额中换了 '+delta+' 个。',
    share:p=>'两份名单每年平均有 '+p+'% 的名额不同。',
    above:'即使把缺失值放在最不利的位置，新名单的平均排名仍较高。',
    below:'即使把缺失值放在最有利的位置，新名单的平均排名仍较低。',
    open:'缺失的结果可能改变两份名单的胜负。'
  }
};
export const verdict=(row,t)=>row.rerank_low>0?t.above:row.rerank_high<0?t.below:t.open;

export function allocation(row,t,fmt) {
  if(!row.year)return t.share(fmt.number(row.changed,1));
  const n=row.slots*row.changed/100;
  return t.fact(fmt.count(row.slots),fmt.number(n,Math.abs(n-Math.round(n))<1e-9?0:2));
}

// Two linear scales, each fixed across the displayed years and the mean.
export function scale(rows) {
  const tick=v=>Math.ceil(v*2)/2;
  const x0=-tick(Math.max(.5,...rows.map(r=>-r.rerank_low)));
  const x1=tick(Math.max(.5,...rows.map(r=>r.rerank_high)));
  const end=tick(Math.max(...rows.map(r=>r.gain)));
  return {x0,x1,end,point:v=>100*(v-x0)/(x1-x0),width:v=>100*v/end};
}
function track(row,s) {
  const box=el('span',undefined,'rank-track'),mark=el('i');
  box.setAttribute('aria-hidden','true');
  if(row) {
    mark.style.left=s.point(row.rerank_low)+'%';
    mark.style.width=s.point(row.rerank_high)-s.point(row.rerank_low)+'%';
  }
  box.append(mark);
  return box;
}
function ticks(start,end,s,fmt) {
  const axis=el('span',undefined,'rank-ticks');
  axis.append(el('span',fmt.number(start,1)),el('span',fmt.number(end,1)));
  if(start<0) {
    const zero=el('b','0');
    zero.style.left=s.point(0)+'%';
    axis.append(zero);
  }
  return axis;
}
export function draw(root,state,lang,seek) {
  const t=captions[lang],fmt=format(lang),rows=annual(state),s=scale(rows);
  const header=el('div',undefined,'rank-head');
  header.append(el('span',t.year),el('span',t.gain),el('span',t.rank));
  const axis=el('div',undefined,'rank-axis');
  axis.setAttribute('aria-hidden','true');
  axis.append(el('span'),ticks(0,s.end,s,fmt),ticks(s.x0,s.x1,s,fmt));
  const band=el('div',undefined,'rank-years');
  band.setAttribute('role','group');
  band.setAttribute('aria-label',t[state.market]+' · '+t.units);
  band.style.setProperty('--zero',s.point(0)+'%');
  for(const r of [...rows,average(rows)]) {
    const b=el('button'),gain=track(),rank=track(r,s);
    const value=fmt.number(r.gain),interval=fmt.range(r.rerank_low,r.rerank_high);
    gain.firstChild.style.width=s.width(r.gain)+'%';
    b.type='button';
    b.dataset.year=r.year??'mean';
    b.setAttribute('aria-pressed',String(state.year===r.year));
    b.setAttribute('aria-label',[t.label(r.year,r.n),t.gain,value,t.rank,interval,t.units].join(' · '));
    b.append(el('strong',r.year??t.avg),gain,el('span',value),rank,el('span',interval));
    b.onclick=()=>seek(r.year);
    band.append(b);
  }
  root.replaceChildren(header,axis,band);
}

export function cover(root,state,lang,update) {
  const t=captions[lang],fmt=format(lang),r=summary(state);
  const heading=el('div',undefined,'rank-heading'),title=el('h2',t.measure);
  title.id='measure';
  heading.append(title,choices(markets.map(key=>[key,t[key]]),state.market,t.market,
    market=>update({market},'.choices [aria-pressed=true]')));
  const bars=el('div',undefined,'rank-chart');
  draw(bars,state,lang,year=>update({year},'.rank-years [aria-pressed=true]'));
  const fact=el('div',undefined,'rank-selected');
  fact.setAttribute('aria-live','polite');
  fact.append(el('b',t[state.market]+' · '+t.label(r.year,r.n)),el('span',allocation(r,t,fmt)+' '+verdict(r,t)));
  const note=el('figcaption',t.units+'. '+t.read);
  if(lang==='zh')note.textContent=t.units+'。'+t.read;
  const link=el('a',t.more);
  link.href=openStudy(state,lang);
  note.append(' ',link);
  root.replaceChildren(heading,bars,fact,note);
}
