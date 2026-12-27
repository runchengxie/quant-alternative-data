import {cohort,featureYear,series,studyLink} from './edition.mjs';

const copy={
  "zh": {
    "head": "旧年报里的新日期",
    "intro": "我们用 185 家美股公司当年的现金指标对照次年盈利。财报可用日期的认定方法，会怎样影响样本量？",
    "claim": "{y} 财年，按数据库的发布日和修订日筛选，一家也没配齐。用 SEC 原始申报可配齐 {original} 家。",
    "noSim": "数据库的这批快照缺少 2025 财年盈利，无法配对。回查 SEC 原始申报，2024 财年能配齐 {original} 家。",
    "cover": "专题目录",
    "edition": "财报版本专题",
    "leaves": "每条线代表一家公司。用 SEC 原始申报能配齐 {original} 家，图中标为橙色。",
    "links": [
      [
        "公司档案　/　汇川技术",
        "直线执行器进入验证阶段",
        "2024 年报里的一项开发项目，一年后进入验证阶段。尚未查到明确订单。",
        "projects.html?project=actuator"
      ],
      [
        "产业关系　/　半导体",
        "台积电项目，谁签的约？",
        "双良节能在 2020 年报里写的是 AP。2024 年报明确写到向台积电供货。",
        "galaxy.html?sector=chips&company=600481&year=2022"
      ],
      [
        "读年报　/　东方电气",
        "两行收入，差了约 11 亿元",
        "营业总收入和营业收入只差一个字。利息和手续费等收入正好补齐差额。",
        "reading.html"
      ]
    ],
    "pick": "选择财年",
    "fy": "{y} 财年"
  },
  "en": {
    "head": "A new date on an old filing",
    "intro": "We took the same 185 US companies and paired each year’s cash measure with earnings a year later. How many pairs survive a change in the filing date rule?",
    "claim": "For FY{y}, screening both publication and revision dates in the financial database leaves no pairs. The original SEC filings give us {original}.",
    "noSim": "The database snapshot lacks FY2025 earnings for a comparison. We can pair {original} companies from the SEC filings for FY2024.",
    "cover": "In this issue",
    "edition": "The filing dates issue",
    "leaves": "Each line represents one company. The {original} orange lines represent the companies we could pair using SEC originals.",
    "links": [
      [
        "Company file　/　Inovance",
        "From development to validation",
        "The linear actuator moved into validation within a year. Neither report confirmed an order.",
        "projects.html?project=actuator"
      ],
      [
        "Semiconductors",
        "Who signed the agreement?",
        "Shuangliang’s FY2020 report names AP on a TSMC project. Its FY2024 report explicitly describes supplying TSMC.",
        "galaxy.html?sector=chips&company=600481&year=2022"
      ],
      [
        "Reading a filing",
        "A gap of RMB 1.1 billion",
        "Dongfang Electric’s income statement separates interest and fee income from operating revenue.",
        "reading.html"
      ]
    ],
    "pick": "Choose a fiscal year",
    "fy": "FY{y}"
  }
};

export function issue(lang,requested) {
  const t=copy[lang];
  const {year,values}=series.find(r=>r.year===requested)??series.find(r=>r.year===featureYear);
  const [snapshot,original]=values;
  const format=s=>s.replace('{y}',year).replace('{original}',original);
  return {t,year,original,cohort,caption:format(t.leaves),period:format(t.fy),
    articles:[[t.head,format(snapshot===null?t.noSim:t.claim),studyLink(year,lang)],
      ...t.links.map(([,title,body,url])=>[title,body,url+'#'+lang])]};
}

// Each stroke represents a count, without identifying or ordering issuers.
export function leaf(i) {
  const f=i/(cohort-1), a=128+f*151, b=45+f*115, d=11+f*182, e=38+f*142;
  return 'M13 '+b+' C90 '+d+' 160 '+(d-4)+' 300 '+a+
    ' C378 '+(d+25)+' 480 '+(e-65)+' 587 '+(e+18);
}
