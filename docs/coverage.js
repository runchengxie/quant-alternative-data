const copy = {
  en: {
    home:'Research', industry:'Chip industry cases', desk:'A SHARES　/　ANNUAL REPORTS', date:'27 DEC 2026 UTC',
    reviewLink:'Checking Beijing’s one-day difference ↗',
    cashTitle:'Which quarter generated more cash?',
    cashUnit:'Hubei Fuxing · 000926 · FY2025 operating cash flow in CNY',
    cashChange:'June reversed the ranking',
    cashWhy:'The correction reduced Q1 cash flow by CNY {shift} and raised Q2 by the same amount. Backdating it to May would reverse the ranking investors saw then.',
    cashSum:'Both reports show a first-half total of CNY {half}. Each bar splits it between Q1 and Q2.',
    cashLabels:['29 Apr 2026 · Original','13 Jun 2026 · Revised','Q1','Q2'],
    cashNotice:'Correction notice · pp. 1–2 ↗',
    title:'Five years of reports for {more} more stocks',
    lead:'We added {added} annual reports for FY2025. We now have five consecutive reports for {current} stock codes, up from {before}. No code has a complete set for FY2016–25.',
    totals:['distinct PDFs','stock codes','code-years','in PDFs'],
    note:'Three code-years have two files each. Each counts once in the chart. A change of stock code can break a run. We have no estimate of total market coverage.',
    decade:'How we used structured financial data for a ten-year study →',
    chart:'Coverage by fiscal year', options:['One year','Two years','Five years','Revenue scan','Ten years'],
    gapTitle:'Reports held and missing for the {early} earlier listings',
    legend:['First 10,000 PDFs','Added in FY2025','First 10,000 PDFs only','On file','Missing','Shorter history','Already complete','Newly complete'],
    columns:['FY','Total','Added','On file','Missing','Found','All','In run'],
    notes:[
      'The first count includes new and previous complete runs. The last counts all stocks with a report that year. A dash means too few years have elapsed. Zero means none qualified.',
      'The archive starts in FY2015. FY2024 is the first possible ten-year endpoint. Each year in the second chart covers the same {early} stocks.',
      'The scan covered only the first 10,000 PDFs. It excluded the six reports with multiple versions. The supplement has no comparable scan.'
    ],
    sides:['What did we add?','Why no full decade?','Reading revenue'],
    samples:['One of the added reports came from the industry archive. The last recovery was Infogem (300085). Each code appears in just one group.',
      'Of the {current} stocks with FY2021–25 reports, {later} listed after 2016. The other {early} lack {gaps} earlier code-years in this archive.',
      'The first scan returned 4,677 candidates. A match here still needs a check against the original statement.'],
    labelsAdded:['New to the archive','Earlier reports, no FY2024','Now two to four years','Now five years or more'],
    labelsGaps:['Missing three years','Missing four years','Missing all five'],
    labelsScan:['Revenue candidates','Need review','Multiple versions'],
    limits:['The groups describe the archive. A stock new to this file set may have listed years ago.',
      'Listing dates use the 2 Dec 2026 structured data snapshot. This screen cannot establish a filing obligation or track a change of code.',
      'Seven of 2,434 adjacent pairs disagree on the prior year. The 300503 example below shows a correction.'],
    single:['Each stock code with a report counts once per fiscal year. The total includes the supplement.'],
    jumps:['Where are the ten-year gaps? →','Back to five years →'],
    secondTitle:'What happened to the 243 revenue gaps?',
    secondNote:'We matched 179 amounts and dates by reading consolidated tables in Java and 13 more by checking the original pages. Another 47 matched only total operating revenue. Four remain open.',
    reading:'Compare the two lines in Dongfang Electric’s report →',
    reader:'How did reported revenue change?',
    basis:'Seven retrospective examples in CNY. NSIG reports in ten thousands of yuan, rounded to 100 yuan. Each row links to the original PDF page. Company revenue cannot be assigned to a named customer.',
    restrictedScope:'Development only · 10–11 training rows per prediction, 16 test rows · Mean absolute error in percentage points, lower is better',
    experiments:['Original split','Exclude the predicted code from training'],
    sensitivity:'With the predicted code excluded, all three errors exceed the baseline. The small original improvement disappears.',
    question:'Did wording changes help estimate next year’s revenue growth?',
    scope:'Development only · 11 training rows, 16 test rows · Mean absolute error in percentage points, lower is better',
    labels:['Baseline','R&D','Inventory','Supplier concentration'],
    caution:'Supplier wording lowered error by 0.10 points. The other two signals raised it. The sample is small, backfilled and may repeat companies across years. No trading conclusion follows.',
    methods:'Methods, limitations and reproduction ↗'
  },
  zh: {
    home:'研究首页', industry:'半导体案例', desk:'A 股　/　年报档案', date:'2026 年 12 月 27 日 UTC',
    reviewLink:'北交所的两列日期相差一天，怎么核对？ ↗',
    cashTitle:'哪一季的经营现金流更高？',
    cashUnit:'福星股份 · 000926 · 2025 年经营活动现金流量净额（元）',
    cashChange:'更正后，二季度反超',
    cashWhy:'一季度调低了 {shift} 元，二季度恰好调高了同样的金额。回看 5 月当时能读到的年报，两个季度的高低顺序正好相反。',
    cashSum:'两版年报的上半年合计都是 {half} 元。每条横线显示两个季度各占多少。',
    cashLabels:['2026 年 4 月 29 日 · 原版','2026 年 6 月 13 日 · 更正后','一季度','二季度'],
    cashNotice:'看更正公告第 1 至 2 页 ↗',
    title:'又有 {more} 只股票集齐了五年年报',
    lead:'补入 {added} 份 2025 财年年报后，能连续查阅 2021 至 2025 财年原件的股票从 {before} 只增加到 {current} 只。按同一代码往前查到 2016 年，还没有一只集齐十年。',
    totals:['去重原件','证券代码','代码与财年组合','原件大小'],
    note:'有 3 个代码在同一财年各有两份文件，图中各算一次。公司换码可能使记录中断。这批样本无法估算全市场覆盖率。',
    decade:'十年研究用的是结构化财务数据，查看研究方法 →',
    chart:'各财年覆盖情况', options:['单年','连续两年','连续五年','营收初筛','连续十年'],
    gapTitle:'2016 年底前已上市的 {early} 只股票，早期年报缺在哪年？',
    legend:['首批 10,000 份','2025 财年补录','仅首批 10,000 份','已有','缺少','未集齐','首批已集齐','补录后集齐'],
    columns:['财年','合计','新增','已有','缺少','候选','当年','集齐'],
    notes:['当年指有该财年原件的代码数。集齐指其中连续年数达标的代码数，新增已包含在内。横杠表示档案年份不足，0 表示查过但没有配齐。',
      '档案始于 2015 财年，到 2023 财年还不足十年。第二张图逐年核对同一批 {early} 只股票。',
      '本次初筛只覆盖首批 10,000 份，单列 6 份多版本文件。补录的原件还没有做同口径检查。'],
    sides:['补录后能追踪几年？','十年还缺多少？','哪些营收可核对？'],
    samples:['江丰电子的年报来自产业研究存档。最近补回的是银之杰（300085）。下表每个代码只算一次。',
      '有五年原件的 {current} 只股票中，{later} 只在 2016 年后上市。其余 {early} 只在 2016 至 2020 财年合计缺 {gaps} 份年报。',
      '首轮提取找到 4,677 份营收候选。读出数字后，还要回到年报原文核对。'],
    labelsAdded:['首次进入这批档案','有早年原件，缺 2024 年','连续两至四年','连续五年或更久'],
    labelsGaps:['缺三年','缺四年','五年都缺'],
    labelsScan:['提取到营收候选','待复核','多版本单列'],
    limits:['首次进入档案的股票也可能已上市多年。',
      '上市日期取自 2026 年 12 月 2 日的结构化数据快照。仅凭上市日期无法判断披露义务，也无法衔接换码记录。',
      '2,434 对相邻年报中，有 7 对的上年金额不一致。下方的 300503 是前期差错更正案例。'],
    single:['各财年按有年报原件的证券代码计数，同一代码同一财年只算一次。新增已包含在合计中。'],
    jumps:['十年原件缺在哪些年份？ →','回看五年覆盖 →'],
    secondTitle:'原先缺营业收入的 243 份，查到了多少？',
    secondNote:'Java 读取合并报表后，179 份金额和公告日吻合。查看原页又找到 13 份。另有 47 份只对上营业总收入，4 份仍待核对。',
    reading:'看东方电气同一张表上的两种收入 →',
    reader:'年报披露的营收有何变化？',
    basis:'七个案例均以人民币元展示。沪硅产业原表使用万元，精确到百元。点击各行打开原文页。公司整体营收不能归到某个客户名下。',
    restrictedScope:'仅用开发集，每次训练 10 至 11 条，测试 16 条。平均绝对误差以百分点计，越低越好。',
    experiments:['原始划分','从训练中排除被预测的代码'],
    sensitivity:'排除被预测代码后，三个指标的误差都高于基准，原先的微弱改善消失了。',
    question:'年报措辞变化能帮我们估算次年营收增速吗？',
    scope:'仅用开发集，训练 11 条，测试 16 条。平均绝对误差以百分点计，越低越好。',
    labels:['基准','研发','存货','供应商集中度'],
    caution:'加入供应商相关措辞后，误差减少约 0.10 个百分点，另两项误差增大。样本少，数据来自事后补录，同一家公司可能跨年出现，无法据此判断交易价值。',
    methods:'查看方法、限制和复现步骤 ↗'
  }
};
const el = id => document.getElementById(id);
function bar(label, value, max, digits) {
  const row = document.createElement('div'), track = document.createElement('i');
  const fill = document.createElement('b'), count = document.createElement('span');
  row.className = 'bar';
  fill.style.width = (100 * value / max) + '%';
  track.append(fill);
  count.textContent = value.toFixed(digits);
  row.append(String(label), track, count);
  return row;
}
// Values are integer fen. Years in the second example both refer to FY2021.
const examples = [
  [[2021,1001728728638,'2022-04-26/1213116317',13],
   [2022,1093014373283,'2023-04-25/1216563400',11],
   [2023,1128822408592,'2024-04-23/1219745367',11],
   [2024,1211340811124,'2025-04-26/1223322208',12],
   [2025,1222128798974,'2026-03-24/1225026551',12]],
  [[2021,113998196755,'2022-04-22/1213019939',10],
   [2021,114028802630,'2023-04-28/1216659965',9]],
  [[2023,260160856867,'2024-04-25/1219801041',8],[2024,360496284784,'2025-04-16/1223102295',8]],
  [[2023,285734325107,'2024-04-27/1219885247',7],[2024,596814793408,'2025-04-19/1223155210',8]],
  [[2023,388834274205,'2024-02-29/1219209620',10],[2024,561774037566,'2025-02-27/1222651596',10]],
  [[2023,319030130000,'2024-04-13/1219596239',8],[2024,338761170000,'2025-04-24/1223237698',8]],
  [[2023,2314926929530,'2024-04-26/1219839886',7],[2024,1303780887767,'2025-04-30/1223420153',7]]
];
const readerText = {
  en:{cases:['002249 · Five years','300503 · Conflicting values','300666 · KFMI','688213 · SmartSens','688082 · ACM Shanghai','688126 · NSIG','600481 · Shuangliang'], annual:'FY2024 revenue growth',
      change:'FY2021 to FY2025 revenue growth', conflict:'The 2022 notes disclose a prior-period error correction. Growth withheld. Difference in CNY',note:'FY2022 · Correction table · p. 178 ↗',page:'p. '},
  zh:{cases:['002249 · 五年变化','300503 · 跨年不一致','300666 · 江丰电子','688213 · 思特威','688082 · 盛美上海','688126 · 沪硅产业','600481 · 双良节能'], annual:'2024 财年营收同比变化',
      change:'2021 至 2025 财年营收累计增长', conflict:'2022 年报附注披露了前期会计差错更正。两个口径分开保留，暂停计算增幅。差额（元）',note:'2022 年报 · 更正明细 · 第 178 页 ↗',page:'第'}
};
function renderExamples(lang) {
  const t = readerText[lang], menu = el('example'), selected = menu.value || String(Math.max(0,t.cases.findIndex(item=>item.startsWith(new URLSearchParams(location.search).get('code')+' '))));
  const amount = new Intl.NumberFormat(lang,{minimumFractionDigits:2,maximumFractionDigits:2});
  menu.replaceChildren(...t.cases.map((name,i)=>new Option(name,String(i))));
  menu.value = selected;
  const show = () => {
    const rows = examples[Number(menu.value)], delta = rows.at(-1)[1]-rows[0][1];
    el('answer').textContent = menu.value !== '1'
      ? (menu.value==='0'?t.change:t.annual)+' '+amount.format(delta*100/rows[0][1])+'%'
      : t.conflict+' '+amount.format(delta/100);
    const correction = el('correction');
    correction.hidden = menu.value !== '1';
    correction.textContent = t.note;
    correction.href = 'https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=178';
    el('filings').replaceChildren(...rows.map(([year,fen,path,page]) => {
      const link = document.createElement('a'), label = document.createElement('span');
      link.href = 'https://static.cninfo.com.cn/finalpage/'+path+'.PDF#page='+page;
      label.textContent = t.page+page+(lang==='zh'?' 页':'')+' ↗';
      const value = document.createElement('span');
      value.textContent = amount.format(fen/100);
      link.append(String(year),value,label);
      return link;
    }));
  };
  menu.onchange = () => {
    history.replaceState(null,'','?code='+t.cases[Number(menu.value)].slice(0,6)+'#'+lang);
    show();
  };
  show();
}

// 000926, FY2025. Integer fen from the two annual reports, confirmed by notice 2026-024.
function drawCash(lang,t) {
  const rows=[
    ['2026-04-29/1225245158.PDF#page=9',57510639607,10848632586],
    ['2026-06-13/1225367351.PDF#page=8',27460924701,40898347492]
  ];
  const money=fen=>(fen/100).toLocaleString(lang,{minimumFractionDigits:2,maximumFractionDigits:2});
  const root='https://static.cninfo.com.cn/finalpage/';
  el('cashNotice').href=root+'2026-06-13/1225367349.PDF#page=1';
  el('cashSum').textContent=t.cashSum.replace('{half}',money(rows[0][1]+rows[0][2]));
  el('cashWhy').textContent=t.cashWhy.replace('{shift}',money(rows[0][1]-rows[1][1]));
  el('cashBars').replaceChildren(...rows.map(([path,q1,q2],i)=>{
    const row=document.createElement('div'), link=document.createElement('a');
    link.href=root+path;
    link.textContent=t.cashLabels[i]+' ↗';
    const bar=document.createElement('i');
    bar.setAttribute('aria-hidden','true');
    row.append(link,bar);
    for(const [j,value] of [q1,q2].entries()) {
      const part=document.createElement('b'), amount=document.createElement('span');
      const label=document.createElement('small'), number=document.createElement('data');
      part.style.width=100*value/(q1+q2)+'%';
      label.textContent=t.cashLabels[2+j];
      number.value=(value/100).toFixed(2);
      number.textContent=money(value);
      amount.append(label,' ',number);
      bar.append(part);
      row.append(amount);
    }
    return row;
  }));
}

const windows = ['1','2','5','revenue','10'];
const revenueCandidates = [0,2,1,1,15,865,1007,983,565,1027,211];

function compareRow(year, value, extra, maximum, lang, gap=false, annual=null) {
  const row=document.createElement('div'), track=document.createElement('i');
  const total=document.createElement('span'), delta=document.createElement('span');
  const held=document.createElement('b'), plus=document.createElement('b');
  const start=value===null?0:gap?value:value-(extra??0);
  row.className='bar'+(value===null?' blank':'');
  held.style.width=(100*start/maximum)+'%';
  plus.className='plus';
  plus.style.width=(100*(extra??0)/maximum)+'%';
  track.setAttribute('aria-hidden','true');
  track.append(held,plus);
  total.textContent=value===null?'—':value.toLocaleString(lang);
  delta.className='delta';
  delta.textContent=extra===null?'':(extra>0 && !gap?'+':'')+extra.toLocaleString(lang);
  row.append(String(year),track,total,delta);
  if(annual!==null) {
    const rest=document.createElement('b'), all=document.createElement('span');
    rest.className='rest';
    rest.style.width=(100*(annual-(value??0))/maximum)+'%';
    all.className='annual';
    all.textContent=annual.toLocaleString(lang);
    row.className+=' with-year';
    track.append(rest);
    row.append(all);
  } else if(extra===null) row.className+=' scan';
  if(value!==null && extra!==null) {
    const t=copy[lang];
    const labels=gap?[t.legend[3],t.legend[4]]:annual!==null?[t.legend[6],t.legend[7]]:[t.legend[0],t.legend[1]];
    row.title=labels[0]+' '+start.toLocaleString(lang)+' · '+labels[1]+' '+extra.toLocaleString(lang);
  }
  return row;
}

function caption(id, names) {
  const parent=el(id);
  parent.replaceChildren(...names.map(name=>{
    const item=document.createElement('span');
    item.textContent=name;
    return item;
  }));
}

function drawCoverage(lang,t) {
  const {base,updated,added,cohort}=archiveGrowth;
  const menu=el('metric'), query=new URLSearchParams(location.search);
  const selected=menu.value || query.get('span');
  menu.replaceChildren(...[0,1,2,4,3].map(i=>new Option(t.options[i],windows[i])));
  menu.value=windows.includes(selected)?selected:'5';
  const stats=[updated.files,updated.codes,updated.code_years].map(n=>n.toLocaleString(lang));
  stats.push((updated.bytes/2**30).toLocaleString(lang,{minimumFractionDigits:1,maximumFractionDigits:1})+' GiB');
  el('totals').replaceChildren(...stats.map((n,i)=>{
    const box=document.createElement('div'), number=document.createElement('strong');
    number.textContent=n;
    box.append(number,t.totals[i]);
    return box;
  }));
  el('decade').href='decade.html#'+lang;

  function update() {
    const index=windows.indexOf(menu.value), key=['codes','pairs','five',null,'ten'][index];
    const scan=key===null, ten=key==='ten', mode=scan?2:ten?1:0;
    const series=updated.years.map((row,i)=>{
      if(scan) return [row.year,revenueCandidates[i],null];
      const value=row[key];
      return [row.year,value,value===null?null:value-base.years[i][key]];
    });
    const context=key==='pairs'||key==='five';
    const max=Math.max(1,...series.map((r,i)=>context?updated.years[i].codes:r[1]));
    el('baseKey').textContent=t.legend[ten?3:scan?2:context?6:0];
    el('extraKey').textContent=t.legend[ten?4:context?7:1];
    el('extraKey').hidden=scan;
    el('restKey').textContent=t.legend[5];
    el('restKey').hidden=!context;
    const [fy,total,change,held,missing,candidates,annual,run]=t.columns;
    el('barHeader').className='caption'+(context?' with-year':scan?' scan':'');
    caption('barHeader',context?[fy,'',run,change,annual]:[fy,'',scan?candidates:total,scan?'':change]);
    const rows=series.flatMap(([y,val,delta],i)=>{
      if(ten && val===null) return [];
      return [compareRow(y,val,delta,max,lang,false,context?updated.years[i].codes:null)];
    });
    el('bars').replaceChildren(...rows.reverse());
    el('earlier').hidden=!ten;
    if(ten) {
      caption('gapHeader',[fy,'',held,missing]);
      el('gapBars').replaceChildren(...cohort.missing.map((n,i)=>
        compareRow(2016+i,cohort.early-n,n,cohort.early,lang,true)).reverse());
    }
    el('unit').textContent=key==='codes'?t.single[0]:t.notes[mode];
    el('side').textContent=t.sides[mode];
    el('sampleNote').textContent=t.samples[mode];
    el('scopeNote').textContent=t.limits[mode];
    const labels=[t.labelsAdded,t.labelsGaps,t.labelsScan][mode];
    const values=[[added.first,added.interrupted,added.short,added.long],cohort.distribution.slice(3),
      [revenueCandidates.reduce((a,n)=>a+n),5317,6]][mode];
    el('partition').replaceChildren(...labels.map((label,i)=>{
      const line=document.createElement('div'), count=document.createElement('b');
      count.textContent=values[i].toLocaleString(lang);
      line.append(label,count);
      return line;
    }));
    const drill=el('drill');
    drill.href='coverage.html?span='+(ten?'5':'10')+'#'+lang;
    drill.textContent=t.jumps[ten?1:0];
    drill.onclick=event=>{
      if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey) return;
      event.preventDefault();
      menu.value=ten?'5':'10';
      menu.onchange();
      menu.focus({preventScroll:true});
      el('compare').scrollIntoView();
    };
  }
  menu.onchange=()=>{
    history.replaceState(null,'','?span='+menu.value+'#'+lang);
    update();
  };
  update();
}

function coverageText(lang) {
  const {base,updated,added,cohort}=archiveGrowth;
  const numbers={
    before:base.years.at(-1).five, current:updated.years.at(-1).five, more:added.long,
    added:updated.files-base.files, early:cohort.early, later:cohort.later,
    gaps:cohort.missing.reduce((total,n)=>total+n,0)
  };
  const fill=s=>s.replace(/\{([a-z]+)\}/g,(_,key)=>numbers[key].toLocaleString(lang));
  const t=copy[lang];
  return {...t,title:fill(t.title),lead:fill(t.lead),gapTitle:fill(t.gapTitle),
    notes:t.notes.map(fill),samples:t.samples.map(fill)};
}

function render() {
  const zh = location.hash === '#zh', lang = zh ? 'zh' : 'en', t = coverageText(lang);
  document.documentElement.lang = zh ? 'zh-CN' : 'en';
  renderAppearance(lang);
  renderExamples(lang);
  el('switch').textContent = zh ? 'English' : '中文';
  el('switch').onclick = () => { location.hash = zh ? 'en' : 'zh'; };
  for (const [id,value] of Object.entries(t)) if (typeof value === 'string' && !['sensitivity','restrictedScope'].includes(id)) el(id).textContent = value;
  el('home').href = 'index.html#' + lang;
  el('reading').href = 'reading.html#'+lang;
  el('industry').href = 'industry.html#' + lang;
  el('methods').href = 'https://github.com/runchengxie/quant-alternative-data/blob/main/docs/research-panel' +
    (zh ? '.zh-CN' : '') + '.md';
  el('reviewLink').href=el('methods').href.replace('research-panel','filing-review');
  drawCash(lang,t);
  drawCoverage(lang,t);
  el('verification').textContent=zh?'五项财务数据与外部记录相符吗？':'How often did five fields agree with the reference?';
  el('verificationNote').textContent=zh?'单独抽取 1,894 份单版本年报，与 2026 年 11 月 21 日的结构化数据快照比较。下图统计金额及实际公告日都相符的份数，分母包括解析失败和缺失。数据源一致不能证明读数正确。':'Separate sample of 1,894 single-version reports against the 21 Nov 2026 structured data snapshot. Counts require both amount and actual announcement date to agree. Missing and failed reads stay in the denominator. Agreement does not establish accuracy.';
  const names=zh?['合并净利润','研发费用','总资产','总负债','经营现金流净额']:['Net profit','R&D expense','Assets','Liabilities','Operating cash flow'];
  el('checks').replaceChildren(...[1660,1563,1721,1721,1720].map((v,i)=>bar(names[i],v,1894,0)));
  el('verificationLink').textContent=zh?'对照方法与错读案例 ↗':'Comparison methods and errors ↗';
  el('verificationLink').href=el('methods').href.replace('research-panel','parser-benchmark');
  const experiment = el('experiment'), choice = experiment.value || 'exclude';
  experiment.replaceChildren(...t.experiments.map((v,i)=>new Option(v,i?'exclude':'original')));
  experiment.value = choice;
  experiment.onchange = () => {
    const exclude = experiment.value === 'exclude';
    el('scope').textContent = exclude ? t.restrictedScope : t.scope;
    el('caution').textContent = exclude ? t.sensitivity : t.caution;
    const scores = exclude ? [15.568,19.348,16.532,15.694] : [15.3663,18.6171,16.3495,15.2708];
    el('scores').replaceChildren(...scores.map((n,i) => bar(t.labels[i],n,Math.max(...scores),3)));
  };
  experiment.onchange();
}
window.onhashchange = render;
render();
const code=new URLSearchParams(location.search).get('code');
if (code==='000926'||readerText.en.cases.some(item=>item.startsWith(code+' '))) {
  // Restore the selected report after the browser restores the previous scroll offset.
  window.addEventListener('pageshow',event=>{
    if(!event.persisted) window.requestAnimationFrame(()=>el(code==='000926'?'cashRevision':'exampleTable').scrollIntoView());
  },{once:true});
}
