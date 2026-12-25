const el = id => document.getElementById(id);
const records = JSON.parse(el('records').textContent);
const routes = [
  {id:'materials', code:'300666', target:'2330', sources:[
    ['kfmi-tsmc-targets-fy2025',22], ['tsmc-2026-initial-budget',4]]},
  {id:'historical', code:'688082', target:'000660', sources:[
    ['acm-skhynix-prospectus-2021',433], ['acm-skhynix-annual-2025',38], ['skhynix-pt7-2026-07-22']]},
  {id:'unknown', code:'688120', target:'000660', sources:[
    ['hwatsing-skhynix-annual-2025',40], ['skhynix-pt7-2026-07-22']]}
];
const copy = {
  en:{
    home:'← 01　R&D disclosures', annual:'02　Annual changes',
    title:'Semiconductor industry map',
    lead:'Which suppliers can we identify in company filings? Select a row to inspect the evidence.',
    limit:'Snapshot · 25 Dec 2026, 09:00 China time. All three cases await independent review. Both investment events were first observed after the seven-day window. No case is scored.',
    rules:'How we check relationships and dates ↗',
    materials:{
      from:'KFMI', to:'TSMC', label:'Materials disclosed',
      question:'What does KFMI supply to TSMC?',
      finding:'KFMI names TSMC as a customer for ultra-high-purity sputtering targets in its 2025 annual report.',
      gap:'TSMC’s initial capital budget does not tell us whether KFMI won a new order or supplied equipment.',
      links:['2025 annual report · p. 22','Budget guidance · p. 4']
    },
    historical:{
      from:'ACM Shanghai', to:'SK hynix', label:'Historical only',
      question:'Does a 2021 contract still apply?',
      finding:'The prospectus lists a cleaning equipment contract with an SK hynix subsidiary in China. The 2025 annual report withholds the names of the five largest customers.',
      gap:'The historical evidence has expired under the study rules. The P&T7 investment filing names no equipment supplier.',
      links:['Prospectus · pp. 433–434','2025 annual report · p. 38','P&T7 filing · 6-K']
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
    limit:'截至北京时间 2026 年 12 月 25 日 09:00，三组关系均待独立复核。两起投资事件首次入库时都已超过七天窗口，本页没有案例参与评分。',
    rules:'查看关系和时间的判定规则 ↗',
    materials:{
      from:'江丰电子', to:'台积电', label:'已披露材料供应',
      question:'江丰电子给台积电供应什么？',
      finding:'江丰电子在 2025 年年报里披露，台积电是其超高纯溅射靶材的客户。',
      gap:'仅凭台积电公布的初始资本预算，无法判断江丰电子是否拿到了新订单，也无法确认它参与了设备供应。',
      links:['2025 年年报 · 第 22 页','资本预算指引 · 第 4 页']
    },
    historical:{
      from:'盛美上海', to:'海力士', label:'仅有历史记录',
      question:'2021 年的合同还能说明今天的关系吗？',
      finding:'盛美上海招股书列过与海力士在华子公司的清洗设备合同。2025 年年报没有公开前五大客户名称。',
      gap:'按本研究的规则，这份历史证据已经过期。海力士 P&T7 项目投资公告也没有列出设备供应商。',
      links:['招股书 · 第 433 至 434 页','2025 年年报 · 第 38 页','P&T7 投资公告 · 6-K']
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
  el('sources').replaceChildren(...route.sources.map(([id,page], i) => {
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
  show(selected, text);
}
window.onhashchange = render;
render();
