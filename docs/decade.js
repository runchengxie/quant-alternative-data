'use strict';
const dictionary={
  en:{
    international:'How far does the evidence travel?',compare:'Market rules and original filings ↗',
    markets:[['Mainland China','Ten fiscal years screened. Six R&D cohorts survive. No verified historical trading access.'],
      ['United States','The database revision screen leaves no testable year. A separate SEC pilot of 186 issuers restores ten cash comparisons and eight R&D comparisons. The selected sample cannot establish trading performance.'],
      ['Hong Kong','Two annual-report cases. Tencent’s cash measure rose from 3.48% to 3.59%. SMIC’s fell from 4.97% to 4.22%. Two firms cannot establish a factor.']],

    home:'← Research',map:'Supply networks',method:'Method & replication ↗',
    status:'A SHARES   /   FY2016–25   /   HISTORICAL RECONSTRUCTION',
    title:['When does profit supported by cash persist?','Does three years of R&D explain more than one?'],
    options:['Cash quality','R&D history'],
    answer:['Cash-backed earnings look stronger only after comparing similar firms. The raw relationship points the other way. The forward prediction gain is small.',
      'Single-year R&D intensity has a stronger raw relationship with future sales growth. After controls, the three-year measure is negatively correlated with growth in all five measurable years.'],
    metrics:['Firm-years at formation','Mean adjusted rank correlation','Positive years'],
    plotTitle:'Next-year operating results',raw:'Raw',adjusted:'Adjusted',
    chartNote:'Select a year. Bars share a zero line and a ±0.30 scale. Dashes indicate missing comparisons. The number on the right is the adjusted correlation.',
    fields:['Annual income & price available','All three statements','Three R&D observations','After all screens','Comparable outcomes','Archived annual reports¹','Forward MAE gain (rank pp)'],
    definitions:['Cash flow from operations less net income, divided by year-end assets. Target: next year’s net income over assets.',
      'R&D expenses weighted 1, 0.8 and 0.64, newest first, divided by current revenue. Target: next year’s sales growth.'],
    pending:'Next fiscal year unavailable.',insufficient:'Too few complete histories for comparison.',
    forecast:'How much does it help a forecast?',gain:'Mean reduction in absolute rank error',unit:'rank percentage points',windows:'forward years',
    model:'Each prediction uses at least three earlier cohorts. The baseline includes industry adjustment, size, valuation, margin, growth, momentum and current profitability or R&D intensity.',
    limits:'The 12-month price spread changes sign under an adverse missing-exit scenario after costs. The data were reconstructed later. No historical trading access or investable alpha has been established.',
    source:'¹ Distinct archived security codes by fiscal year, counted separately from the financial sample. Financials and prices use local structured data snapshots. No missing R&D values are filled with zeros. Updated 26 Dec 2026 UTC.',
    private:'Private price diagnostics',table:['FY','Months','Comparable names¹','Rank IC','Gross spread','Cost stress','Adverse exits','Missing high / low'],
    risk:'¹ Number of securities in the correlation. Spreads compare the top and bottom fifths. Costs deduct 25 bp per transaction on both legs. The adverse scenario assigns −100% to missing high exits and +100% to missing low exits. This is a scenario, not a loss bound.'
  },
  zh:{
    international:'同一个问题，换个市场还成立吗？',compare:'各市场口径与原报 ↗',
    markets:[['沪深 A 股','筛查十个财年，研发指标只有六个年度可分组。历史交易时点未核实。'],
      ['美股','数据库快照加上修订日限制后，没有一年满足分组条件。另查 186 家公司的 SEC 原始申报，现金指标有十年可测，研发有八年。选定样本不能证明交易表现。'],
      ['港股','腾讯的现金支撑指标从 3.48% 升到 3.59%，中芯国际从 4.97% 降到 4.22%。两家公司仅作原文核对。']],

    home:'← 研究首页',map:'产业图谱',method:'研究方法与复现 ↗',
    status:'沪深 A 股　/　2016 至 2025 财年　/　事后重建',
    title:['有现金流支撑的利润，次年能延续吗？','看三年研发投入，比只看一年多知道什么？'],
    options:['利润的现金支撑','研发投入历史'],
    answer:['直接比较时，现金支撑指标与下一年盈利能力负相关。控制行业、当期盈利等因素后，九年都转为正相关，但实际预测误差只略有下降。',
      '单年研发费用率与次年营收增速的原始相关性更高。控制当期研发等因素后，三年指标在五个可比较年份均为负相关。'],
    metrics:['分组时的公司年度数','调整后平均排名相关性','正相关年份'],
    plotTitle:'与下一年经营结果的相关性',raw:'原始',adjusted:'调整后',
    chartNote:'点年份看样本。中线为零，左右刻度为 ±0.30。右端数字为调整后相关性，横线表示没有可比结果。',
    fields:['年报与行情可用','三表关键字段齐全','连续三年有研发费用','通过全部筛选','可比较次年结果','独立归档的证券数¹','排名误差改善（百分点）'],
    definitions:['经营现金流净额减净利润，再除以期末资产。检验下一年净利润与期末资产之比。','研发费用从近到远按 1、0.8、0.64 加权，再除以当年营收。检验下一年营收增速。'],
    pending:'暂缺下一财年的结果。',insufficient:'满足连续披露条件的可比样本不足。',
    forecast:'对预测究竟有多大帮助？',gain:'平均绝对排名误差降低',unit:'个排名百分点',windows:'个向前检验年度',
    model:'每次只用此前至少三个年度的样本训练。基准考虑行业、规模、估值、净利率、营收增长、动量，以及当期盈利能力或研发费用率。',
    limits:'扣除假设成本后，如果对缺失退出价格作不利假设，十二个月的平均组间价差就会转负。数据为事后重建，未验证历史可得性，尚不能认定存在可交易的超额收益。',
    source:'¹ 原件归档按财年统计不同证券代码，与结构化财务样本分开计数。财务和行情来自本地结构化数据快照。未披露的研发费用不填零。更新于 2026 年 12 月 26 日 UTC。',
    private:'本地价格检验',table:['财年','月数','可比证券¹','排名相关','毛价差','计费后','不利退出','缺价高组 / 低组'],
    risk:'¹ 可比证券数用于计算相关性。价差取排名最高和最低各五分之一的等权均值之差。两组买卖各扣 25 个基点。缺价时按高组亏损 100%、低组上涨 100% 做压力测试，实际损失可能更大。'
  }
};
const el=id=>document.getElementById(id);
function add(parent,tag,text=''){
  const node=document.createElement(tag);
  node.textContent=text;
  parent.append(node);
  return node;
}
let selected=2024;
function render(){
  const lang=location.hash==='#zh'?'zh':'en', t=dictionary[lang];
  const index=Number(new URLSearchParams(location.search).get('study')==='rd');
  const nf=new Intl.NumberFormat(lang);
  const {rows,summary}=decadeData[index];
  const signed=v=>(v>0?'+':'')+v.toFixed(3);
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  document.title=t.title[index];
  for(const id of ['home','map','method','status','plotTitle','chartNote','forecast','limits','source']) el(id).textContent=t[id];
  el('home').href='index.html#'+lang;
  el('map').href='galaxy.html#'+lang;
  el('method').href='https://github.com/runchengxie/quant-fundamental-research/blob/main/docs/decade'+(lang==='zh'?'.zh-CN':'')+'.md';
  el('switch').textContent=lang==='zh'?'English':'中文';
  el('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  el('title').textContent=t.title[index];
  el('answer').textContent=t.answer[index];
  ['cash','rd'].forEach((id,i)=>{
    el(id).textContent=t.options[i];
    el(id).setAttribute('aria-pressed',String(i===index));
    el(id).onclick=()=>{
      const url=new URL(location.href);
      url.searchParams.set('study',id);
      if(location.protocol==='file:') location.href=url.href;
      else {history.replaceState(null,'',url);render()}
    };
  });
  el('metrics').replaceChildren();
  const figures=[nf.format(rows.reduce((a,r)=>a+r.cohort,0)),signed(summary.mean),summary.positive+' / '+summary.n];
  figures.forEach((v,i)=>add(add(el('metrics'),'div',t.metrics[i]),'b',v));
  el('key').replaceChildren();
  for(const name of [t.raw,t.adjusted]) add(el('key'),'span',name);
  function choose(row){
    selected=row.year;
    for (const btn of el('chart').children) btn.setAttribute('aria-pressed',String(btn.dataset.year===String(selected)));
    el('focusYear').textContent='FY '+selected;
    el('counts').replaceChildren();
    const values=[row.annual,row.inputs,row.cohort,row.n,row.archived,row.gain==null?null:signed(row.gain*100)];
    values.forEach((v,i)=>{
      add(el('counts'),'dt',t.fields[[0,index+1,3,4,5,6][i]]);
      add(el('counts'),'dd',v==null?'—':typeof v==='number'?nf.format(v):v);
    });
    el('detail').textContent=t.definitions[index]+(row.n?'':' '+(row.year===2025?t.pending:t.insufficient));
  }
  el('chart').replaceChildren();
  for(const row of rows){
    const button=add(el('chart'),'button');
    button.dataset.year=row.year;
    button.onclick=()=>choose(row);
    add(button,'span',row.year);
    const track=add(button,'span');
    const info=[row.year];
    track.className='track';
    for(const field of ['raw','adjusted']){
      const value=row[field];
      if(value==null) continue;
      const bar=add(track,'i');
      bar.className=field;
      bar.style.width=Math.abs(value)/.6*100+'%';
      bar.style.marginLeft=50+Math.min(value,0)/.6*100+'%';
      info.push(t[field]+' '+signed(value));
    }
    button.title=info.join(' · ');
    button.setAttribute('aria-label',button.title+(row.n?'':' —'));
    add(button,'span',row.adjusted==null?'—':signed(row.adjusted));
  }
  choose(rows.find(r=>r.year===selected));
  el('finding').textContent=[t.gain,(summary.gain*100).toFixed(3),t.unit,'·',summary.windows,t.windows].join(' ')+(lang==='zh'?'。':'. ')+t.model;
  el('exit-link').href='exits.html#'+lang;
  el('exit-link').textContent=lang==='zh'?'查 176 次缺价的原因和后续报价 →':'Trace the 176 missing prices →';
  el('international').textContent=t.international;
  el('markets').replaceChildren();
  for (const [market,note] of t.markets) {
    const item=add(el('markets'),'p');
    add(item,'strong',market);
    item.append(' · '+note);
  }
  el('vintage').textContent=lang==='zh'?'查看美股逐年配对 →':'Explore US filing years →';
  el('vintage').href='vintages.html#'+lang;
  el('compare').textContent=t.compare;
  el('compare').href=el('method').href.replace('decade','international');
  if(decadeData[index].prices){
    el('home').hidden=el('map').hidden=el('vintage').hidden=el('exit-link').hidden=true;
    const node=el('diagnostics');
    node.hidden=false;node.replaceChildren();
    add(node,'h2',t.private);
    const table=add(node,'table'), head=add(table,'tr');
    for(const title of t.table) add(head,'th',title);
    for(const [y,m,r] of decadeData[index].prices){
      const tr=add(table,'tr');
      const pct=v=>(v*100).toFixed(2)+'%';
      for(const cell of [y,m,r.comparable,signed(r.partial),pct(r.spread),pct(r.stress),pct(r.adverse),r.missing_high+' / '+r.missing_low]) add(tr,'td',cell);
    }
    add(node,'small',t.risk);
  }
}
window.onhashchange=render;
render();
