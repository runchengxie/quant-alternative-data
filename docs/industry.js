const el = id => document.getElementById(id);
const records = JSON.parse(el('records').textContent);
const routes = [
  {id:'materials', code:'300666', target:'2330', sources:[
    ['kfmi-tsmc-fy2023',22], ['kfmi-tsmc-fy2024',21],
    ['kfmi-tsmc-targets-fy2025',22], ['tsmc-2026-initial-budget',4]]},
  {id:'vapor', code:'600481', target:'2330', sources:[['shuangliang-tsmc-fy2024',14]]},
  {id:'targets', code:'300666', target:'000660', sources:[
    ['kfmi-hynix-fy2023',22], ['kfmi-hynix-fy2024',21]]},
  {id:'buyer', code:'688213', target:'2330', sources:[
    ['smartsens-tsmc-fy2023',27], ['smartsens-tsmc-fy2024',28]]},
  {id:'historical', code:'688082', target:'000660', sources:[
    ['acm-skhynix-prospectus-2021',433], ['acm-hynix-fy2023',5], ['acm-hynix-fy2024',5],
    ['acm-skhynix-annual-2025',38], ['skhynix-pt7-2026-07-22']]},
  {id:'wafer', code:'688126', target:'2330', sources:[
    ['nsig-tsmc-fy2024',14], ['nsig-tsmc-fy2024',20]]},
  {id:'foundry', code:'300666', target:'688981', sources:[
    ['kfmi-smic-fy2023',22], ['kfmi-smic-fy2024',21]]},
  {id:'partner', code:'688213', target:'005930', sources:[['smartsens-samsung-fy2024',28]]},
  {id:'unknown', code:'688120', target:'000660', sources:[
    ['hwatsing-skhynix-annual-2025',40], ['skhynix-pt7-2026-07-22']]}
];
// Annual reports use the fiscal year. Other documents use the event year.
function sourceYear(id) {
  return id.match(/20[12][0-9]/)[0];
}
const copy = {
  en:{
    home:'← 01　R&D disclosures', annual:'02　Annual changes',
    title:'Semiconductor industry map',
    lead:'Which suppliers can we identify in company filings? Select a row to inspect the evidence.',
    limit:'Snapshot · 25 Dec 2026 UTC. All nine cases await independent review. Both investment events were first observed after the seven-day window. No case is scored.',
    rules:'How we check relationships and dates ↗',
    materials:{
      from:'KFMI', to:'TSMC', label:'Materials disclosed',
      question:'What does KFMI supply to TSMC?',
      finding:'KFMI names TSMC as a customer for ultra-high-purity sputtering targets in its 2025 annual report.',
      gap:'TSMC’s initial capital budget does not tell us whether KFMI won a new order or supplied equipment.',
      links:['2023 · p. 22','2024 · p. 21','2025 annual report · p. 22','Budget guidance · p. 4']
    },
    vapor:{
      from:'Shuangliang', to:'TSMC', label:'Vaporizers disclosed',
      question:'Does the division total tell us what TSMC spent?',
      finding:'Shuangliang reports continued sales of vaporizers to TSMC in its 2024 annual report.',
      gap:'The order total covers the entire heat exchanger division. The report does not assign that amount to TSMC or a new project.',
      links:['2024 annual report · p. 14']
    },
    targets:{
      from:'KFMI', to:'SK hynix', label:'Materials disclosed',
      question:'Which relationship appears in both years?',
      finding:'KFMI names SK hynix as a customer for sputtering targets in its 2023 and 2024 reports.',
      gap:'The two disclosures do not establish order growth or a contract for the P&T7 plant.',
      links:['2023 annual report · p. 22','2024 annual report · p. 21']
    },
    buyer:{
      from:'SmartSens', to:'TSMC', label:'← TSMC supplies SmartSens',
      question:'Who buys from whom?',
      finding:'SmartSens lists TSMC among its main suppliers in both annual reports when discussing outsourced manufacturing risks.',
      gap:'This makes SmartSens the customer. The disclosures give no basis for counting equipment orders from TSMC or assuming a benefit from its capital spending.',
      links:['2023 annual report · p. 27','2024 annual report · p. 28']
    },
    historical:{
      from:'ACM Shanghai', to:'SK hynix', label:'Prior customer',
      question:'Does a 2021 contract still apply?',
      finding:'ACM Shanghai disclosed a contract in 2021 and named SK hynix as a customer in its 2023 and 2024 reports. The 2025 report withholds the top five customer names.',
      gap:'The 2021 contract evidence has expired. Later customer references do not establish new orders. The P&T7 investment filing names no equipment supplier.',
      links:['Prospectus · pp. 433–434','2023 · p. 5','2024 · p. 5','2025 annual report · p. 38','P&T7 filing · 6-K']
    },
    wafer:{
      from:'NSIG', to:'TSMC', label:'Customer named',
      question:'Does qualification establish an order?',
      finding:'NSIG names TSMC as a customer on page 14 and describes its supplier qualification on page 20.',
      gap:'Neither passage specifies an order size, wafer specification or factory.',
      links:['2024 · Customer list · p. 14','2024 · Qualification · p. 20']
    },
    foundry:{
      from:'KFMI', to:'SMIC', label:'Materials disclosed',
      question:'Does KFMI name SMIC in both years?',
      finding:'Both reports identify SMIC among customers for high-purity sputtering targets.',
      gap:'The reports do not establish how SMIC’s share of purchases changed.',
      links:['2023 · p. 22','2024 · p. 21']
    },
    partner:{
      from:'SmartSens', to:'Samsung Electronics', label:'← Samsung supplies SmartSens',
      question:'Which company is the supplier?',
      finding:'SmartSens lists Samsung Electronics as a major supplier in its outsourced production risk discussion.',
      gap:'The passage does not separate procurement amounts by supplier.',
      links:['2024 · p. 28']
    },
    unknown:{
      from:'Hwatsing', to:'SK hynix', label:'Unknown',
      question:'Can we rule out a relationship?',
      finding:'A text search of Hwatsing’s 2025 annual report found no mention of SK hynix. The company withheld some customer and supplier names.',
      gap:'The search leaves the relationship unresolved. We exclude Hwatsing from the comparison group.',
      links:['2025 annual report · pp. 11, 40','P&T7 filing · 6-K']
    }
  },
  zh:{
    home:'← 01　研发披露', annual:'02　年报变化',
    title:'半导体产业图谱',
    lead:'哪些供货关系能从公告里查到？选一行，查看原文和还没弄清的问题。',
    limit:'截至 2026 年 12 月 25 日（UTC），九组关系均待独立复核。两起投资事件首次入库时都已超过七天窗口，本页没有案例参与评分。',
    rules:'查看关系和时间的判定规则 ↗',
    materials:{
      from:'江丰电子', to:'台积电', label:'已披露材料供应',
      question:'江丰电子给台积电供应什么？',
      finding:'江丰电子在 2025 年年报里披露，台积电是其超高纯溅射靶材的客户。',
      gap:'仅凭台积电公布的初始资本预算，无法判断江丰电子是否拿到了新订单，也无法确认它参与了设备供应。',
      links:['2023 年 · 第 22 页','2024 年 · 第 21 页','2025 年年报 · 第 22 页','资本预算指引 · 第 4 页']
    },
    vapor:{
      from:'双良节能', to:'台积电', label:'已披露汽化器供应',
      question:'能把事业部订单总额算给台积电吗？',
      finding:'双良节能在 2024 年年报里披露，公司持续向台积电供应汽化器。',
      gap:'同段披露的订单总额属于整个换热器事业部，不能据此推算台积电的采购金额，也不能认定来自新项目。',
      links:['2024 年年报 · 第 14 页']
    },
    targets:{
      from:'江丰电子', to:'海力士', label:'已披露材料供应',
      question:'哪项供货关系连续两年出现在年报里？',
      finding:'江丰电子在 2023 年和 2024 年年报中都提到向海力士供应溅射靶材。',
      gap:'连续披露不能证明订单增长，也无法确认是否参与 P&T7 项目。',
      links:['2023 年年报 · 第 22 页','2024 年年报 · 第 21 页']
    },
    buyer:{
      from:'思特威', to:'台积电', label:'← 台积电向思特威供货',
      question:'谁向谁采购？',
      finding:'思特威连续两年在讨论委外生产风险时，把台积电列为主要供应商之一。',
      gap:'思特威在这段关系中是采购方。不能把它列为台积电的设备供应商，也不能从这两段披露判断扩产对它的影响。',
      links:['2023 年年报 · 第 27 页','2024 年年报 · 第 28 页']
    },
    historical:{
      from:'盛美上海', to:'海力士', label:'曾列为客户',
      question:'2021 年的合同还能说明今天的关系吗？',
      finding:'盛美上海在 2021 年披露过清洗设备合同，2023 和 2024 年年报又把海力士列为客户。2025 年年报没有公开前五大客户名称。',
      gap:'按本研究的规则，2021 年合同证据已过期。后续客户名单不能证明有新订单。海力士 P&T7 项目投资公告也没有列出设备供应商。',
      links:['招股书 · 第 433 至 434 页','2023 年 · 第 5 页','2024 年 · 第 5 页','2025 年年报 · 第 38 页','P&T7 投资公告 · 6-K']
    },
    wafer:{
      from:'沪硅产业', to:'台积电', label:'披露客户名称',
      question:'取得供应商资格就能确认订单吗？',
      finding:'沪硅产业在第 14 页将台积电列为客户，又在第 20 页披露已成为其合格供应商。',
      gap:'两处都未列明订单金额、具体硅片规格或工厂。',
      links:['2024 年客户名单 · 第 14 页','2024 年供应商资格 · 第 20 页']
    },
    foundry:{
      from:'江丰电子', to:'中芯国际', label:'已披露材料供应',
      question:'江丰电子连续两年都提到了中芯国际吗？',
      finding:'两份年报均披露，公司向中芯国际等厂商供应高纯溅射靶材。',
      gap:'无法据此判断中芯国际的采购占比变化。',
      links:['2023 年 · 第 22 页','2024 年 · 第 21 页']
    },
    partner:{
      from:'思特威', to:'三星电子', label:'← 三星电子向思特威供货',
      question:'谁是供应商？',
      finding:'思特威在介绍委外生产风险时把三星电子列为主要供应商。',
      gap:'该段未单列各供应商的采购金额。',
      links:['2024 年 · 第 28 页']
    },
    unknown:{
      from:'华海清科', to:'海力士', label:'关系不明',
      question:'年报没写海力士，就能排除供货关系吗？',
      finding:'在华海清科 2025 年年报里没有搜到海力士的名字。公司也说明，部分客户和供应商名称涉及商业秘密。',
      gap:'现有材料无法排除双方有业务往来。研究中不能把华海清科当作无关联的对照公司。',
      links:['2025 年年报 · 第 11、40 页','P&T7 投资公告 · 6-K']
    }
  }
};
let selected = routes[0];
function show(route, text) {
  selected = route;
  for (const button of el('routes').children) {
    button.setAttribute('aria-pressed', String(button.id === route.id));
  }
  const item = text[route.id];
  el('status').textContent = item.label;
  for (const key of ['question','finding','gap']) el(key).textContent = item[key];
  el('sources').replaceChildren(...route.sources.flatMap(([id,page], i) => {
    const year = el('sourceYear').value;
    if (year && sourceYear(id) !== year) return [];
    const link = document.createElement('a');
    link.href = records[id] + (page ? '#page=' + page : '');
    link.textContent = item.links[i] + ' ↗';
    return link;
  }));
}
function render() {
  const zh = location.hash === '#zh', lang = zh ? 'zh' : 'en', text = copy[lang];
  document.documentElement.lang = zh ? 'zh-CN' : 'en';
  renderAppearance(lang);
  el('coverage').href='coverage.html#'+lang;
  el('coverage').textContent=lang==='zh'?'05　年报覆盖 →':'05　Coverage →';
  el('galaxy').href='galaxy.html#'+lang;
  el('galaxy').textContent=lang==='zh'?'04　供应关系网络 →':'04　Supply network →';
  el('switch').textContent = zh ? 'English' : '中文';
  el('switch').onclick = () => { location.hash = zh ? 'en' : 'zh'; };
  for (const key of ['title','lead','limit','home','annual','rules']) el(key).textContent = text[key];
  el('home').href = 'index.html#' + lang;
  el('annual').href = 'changes.html#' + lang;
  el('rules').href = 'https://github.com/runchengxie/quant-alternative-data/blob/main/docs/x1' +
    (zh ? '.zh-CN' : '') + '.md';
  el('routes').replaceChildren(...routes.map(route => {
    const button = document.createElement('button'), item = text[route.id];
    button.id = route.id;
    button.onclick = () => show(route, text);
    for (const [name,code] of [[item.from,route.code],[item.label],[item.to,route.target]]) {
      const node = document.createElement('span');
      node.textContent = name;
      if (code) {
        const ticker = document.createElement('small');
        ticker.textContent = code;
        node.append(ticker);
      }
      button.append(node);
    }
    return button;
  }));
  const search = el('search');
  search.placeholder = zh ? '搜公司名或证券代码' : 'Search company or ticker';
  search.setAttribute('aria-label', search.placeholder);
  el('empty').textContent = zh ? '没有匹配的关系，试试 2330。' : 'No matching relationship. Try 2330.';
  const year = el('sourceYear'), current = year.value;
  const all = zh ? '所有资料年份' : 'All source years';
  year.setAttribute('aria-label', all);
  const years = [...new Set(Object.keys(records).map(sourceYear))].sort();
  year.replaceChildren(new Option(all,''), ...years.map(y => new Option(y,y)));
  year.value = current;
  el('yearNote').textContent = zh
    ? '按年报财年或事件年筛选原文。解读仍采用全部资料，不能用来回放当年的判断。'
    : 'Filter sources by fiscal or event year. Commentary uses all years and cannot replay historical decisions.';
  year.onchange = search.oninput = () => {
    const term = search.value.trim().toLowerCase();
    const matches = routes.filter(route => {
      const names = [copy.en,copy.zh].flatMap(t => [t[route.id].from,t[route.id].to]);
      const match = [route.code,route.target,...names].some(v => v.toLowerCase().includes(term))
        && (!year.value || route.sources.some(([id]) => sourceYear(id) === year.value));
      el(route.id).hidden = !match;
      return match;
    });
    el('empty').hidden = matches.length > 0;
    el('relation').hidden = !matches.length;
    if (matches.length) show(matches.includes(selected) ? selected : matches[0], text);
  };
  search.oninput();
}
window.onhashchange = render;
render();
