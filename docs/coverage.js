// Reviewed aggregates only. Columns count codes ending a 1, 2 or 5 year run.
// FY, distinct codes ending runs of 1/2/5 years, revenue candidates, multiple-version files.
const years = [
  [2015,3,0,0,0,0],[2016,3,0,0,2,0],[2017,3,0,0,1,0],[2018,3,0,0,1,0],
  [2019,44,0,0,15,0],[2020,1627,26,0,865,0],[2021,1925,1485,0,1007,0],
  [2022,1984,1801,0,983,0],[2023,2064,1889,23,565,4],
  [2024,2054,1971,1263,1027,2],[2025,287,287,263,211,0]
];
const copy = {
  en: {
    home:'Research', industry:'Industry map', date:'26 DEC 2026 UTC　/　FIRST 10,000 PDFs',
    title:'How many companies can we follow for five years?',
    totals:['Distinct PDFs','Codes','Code-years','Five years to 2025'],
    note:'Three code-years have multiple files. We count each once. Coverage follows security codes and can split companies that changed codes.',
    chart:'Coverage by fiscal year', options:['Single year','Two consecutive years','Five consecutive years','Revenue candidates'],
    unit:'Count by final fiscal year. Revenue candidates exclude multiple versions. Each view has its own scale.',
    sampleNote:'1,263 codes span FY2020–24 and 263 span FY2021–25. The later FY2025 collection is excluded.',
    secondTitle:'What happened to the 243 revenue gaps?',
    secondNote:'We matched 179 amounts and dates by reading consolidated tables in Java and 13 more by checking the original pages. Another 47 matched only total operating revenue. Four remain open.',
    reading:'Compare the two lines in Dongfang Electric’s report →',
    reader:'How did reported revenue change?',
    basis:'Seven retrospective examples in CNY. NSIG reports in ten thousands of yuan, rounded to 100 yuan. Each row links to the original PDF page. Company revenue cannot be assigned to a named customer.',
    audit:'Of 10,000 PDFs, 4,677 yielded revenue candidates, 5,317 need review and six were withheld as multiple versions. Seven of 2,434 consecutive pairs disagreed on the prior year.',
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
    home:'研究首页', industry:'半导体案例', date:'2026 年 12 月 26 日 UTC　/　首批 10,000 份原件',
    title:'有多少家公司能连续追踪五年？',
    totals:['去重原件','证券代码','证券年度','截至 2025 连续五年'],
    note:'有 3 个证券年度各有多份文件，统计时各算一次。这里按证券代码追踪，公司换码会导致记录中断。',
    chart:'各财年覆盖情况', options:['单年','连续两年','连续五年','营收候选'],
    unit:'按结束财年计数。营收候选排除多版本。各视图按自身最大值缩放。',
    sampleNote:'1,263 个代码集齐 2020 至 2024 财年的年报，263 个集齐 2021 至 2025 财年。后续补采不计入本快照。',
    secondTitle:'原先缺营业收入的 243 份，查到了多少？',
    secondNote:'Java 读取合并报表后，179 份金额和公告日吻合。查看原页又找到 13 份。另有 47 份只对上营业总收入，4 份仍待核对。',
    reading:'看东方电气同一张表上的两种收入 →',
    reader:'年报披露的营收有何变化？',
    basis:'七个案例均以人民币元展示。沪硅产业原表使用万元，精确到百元。点击各行打开原文页。公司整体营收不能归到某个客户名下。',
    audit:'10,000 份原件中，4,677 份提取到营收候选，5,317 份待复核，6 份因多版本单列。2,434 对相邻年报中，7 对的上年金额不一致。',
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
  menu.onchange = () => {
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
  menu.onchange();
}
function render() {
  const zh = location.hash === '#zh', lang = zh ? 'zh' : 'en', t = copy[lang];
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
  el('totals').replaceChildren(...[10000,2226,9997,263].map((n,i) => {
    const box = document.createElement('div'), number = document.createElement('strong');
    number.textContent = n.toLocaleString(lang);
    box.append(number,t.totals[i]);
    return box;
  }));
  const menu = el('metric'), previous = menu.value || '3';
  menu.replaceChildren(...t.options.map((label,i) => new Option(label,String(i+1))));
  menu.value = previous;
  menu.onchange = () => {
    const col = Number(menu.value), max = Math.max(...years.map(r => r[col]));
    el('bars').replaceChildren(...years.map(r => bar(r[0],r[col],max,0)));
  };
  menu.onchange();
  el('verification').textContent=zh?'五项财务数据与外部记录相符吗？':'How often did five fields agree with the reference?';
  el('verificationNote').textContent=zh?'单独抽取 1,894 份单版本年报，与 2026 年 11 月 21 日的 Tushare 快照比较。下图统计金额及实际公告日都相符的份数，分母包括解析失败和缺失。数据源一致不能证明读数正确。':'Separate sample of 1,894 single-version reports against the 21 Nov 2026 Tushare snapshot. Counts require both amount and actual announcement date to agree. Missing and failed reads stay in the denominator. Agreement does not establish accuracy.';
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
