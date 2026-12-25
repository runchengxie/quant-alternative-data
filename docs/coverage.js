// Reviewed aggregates only. Columns count codes ending a 1, 2 or 5 year run.
const years = [
  [2015,3,0,0],[2016,3,0,0],[2017,3,0,0],[2018,3,0,0],[2019,3,0,0],[2020,3,0,0],
  [2021,23,0,0],[2022,23,20,0],[2023,441,20,0],[2024,742,438,0],[2025,50,50,20]
];
const copy = {
  en: {
    home:'01　Research', industry:'03　Industry map', date:'25 DEC 2026　/　FIXED SNAPSHOT',
    title:'How many companies can we follow for five years?',
    totals:['Verified PDFs','Codes','Code-years','Five years to 2025'],
    note:'Three code-years have multiple files. We count each once. Coverage follows security codes and can split companies that changed codes.',
    chart:'Coverage by fiscal year', options:['Single year','Two consecutive years','Five consecutive years'],
    unit:'Codes ending the selected period in each year. Each chart scales to its own maximum.',
    simulation:'If the first 9,000 index candidates all succeed, the initial 1,000 files plus those candidates would cover 1,263 codes for 2020–24 and just 24 for 2021–25. The 2025 index remains incomplete.',
    swap:'A separate simulation used the first 320 completed index queries. Swapping 864 candidates within the same budget could raise 2021–25 coverage to 198 without losing any 2020–24 sets. No queue was changed.',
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
    home:'01　研究首页', industry:'03　产业图谱', date:'2026 年 12 月 25 日　/　固定快照',
    title:'有多少家公司能连续追踪五年？',
    totals:['已核验原件','证券代码','证券年度','截至 2025 连续五年'],
    note:'有 3 个证券年度各有多份文件，统计时各算一次。这里按证券代码追踪，公司换码会导致记录中断。',
    chart:'各财年覆盖情况', options:['单年','连续两年','连续五年'],
    unit:'数字表示截至该财年满足条件的证券代码数。每张图按各自的最大值缩放。',
    simulation:'假设初始 1,000 份之外，索引中前 9,000 个候选全部取得，预计有 1,263 个代码集齐 2020 至 2024 年年报，只有 24 个集齐 2021 至 2025 年。2025 财年索引仍在补查。',
    swap:'另用前 320 份索引回执模拟，在相同预算下替换 864 个候选，预计能集齐 2021 至 2025 年的代码可增至 198 个，同时保留全部 2020 至 2024 年组合。下载顺序尚未调整。',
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
function render() {
  const zh = location.hash === '#zh', lang = zh ? 'zh' : 'en', t = copy[lang];
  document.documentElement.lang = zh ? 'zh-CN' : 'en';
  renderAppearance(lang);
  el('switch').textContent = zh ? 'English' : '中文';
  el('switch').onclick = () => { location.hash = zh ? 'en' : 'zh'; };
  for (const [id,value] of Object.entries(t)) if (typeof value === 'string' && !['sensitivity','restrictedScope'].includes(id)) el(id).textContent = value;
  el('home').href = 'index.html#' + lang;
  el('industry').href = 'industry.html#' + lang;
  el('methods').href = 'https://github.com/runchengxie/quant-alternative-data/blob/main/docs/research-panel' +
    (zh ? '.zh-CN' : '') + '.md';
  el('totals').replaceChildren(...[1300,764,1297,20].map((n,i) => {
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
