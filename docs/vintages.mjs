import {issueYear} from './annotations.mjs';
import {years} from './vintage-data.mjs';
import {topic} from './library.mjs';

const text={
  en:{
    status:'UNITED STATES   /   ORIGINAL 10-K FILINGS   /   EXPLORATORY',
    title:'Why did US earnings pairs disappear?',
    answer:'The snapshot often contains a later version of an earlier report. Matching each original SEC filing by its accession number restores ten years of comparisons.',
    fiscal:'Fiscal year', cohort:'The same 185 issuers · usable cash pairs',
    sources:['Database · latest version','Database · first date only','Database · both dates','SEC · original 10-K'],
    legend:'All bars use 185 issuers as the denominator. Each pair needs the current cash measure and next year’s return on assets. The first two rows can include later information.',
    why:'What changed?',issue:'Each statement needs a publication date and a recorded revision date by May 31 of the following year. A later date does not tell us whether the amount changed. The SEC comparison uses the original accession and reporting period, including for the following year.',
    absent:'This database snapshot ends at FY2024 for eligible income statements. It cannot supply the next year’s result. A dash means unavailable.',
    scope:'SEC filings · 186 issuers with verified indexes',
    approach:'Of 191 issuers, five have unresolved directory dates. One of the remaining 186 has multiple vendor identifiers. Only the source comparison above excludes that issuer.',
    metrics:['Cash inputs','Next-year pairs','R&D pairs'],relationship:'Next-year operating results',
    options:['Cash quality','R&D history'],
    definition:['Cash from operations less net income, divided by assets. Compare with next-year net income over assets, controlling for current profitability and industry.',
      'Three years of R&D expense weighted 1, 0.8 and 0.64, divided by revenue. Compare with next-year revenue growth, controlling for current R&D intensity and industry.'],
    columns:['FY','Pairs','Raw','Adjusted'],
    finding:['The adjusted rank correlation is positive in ten years, averaging +0.246. The raw relationship is negative in nine. The sign depends on what is held constant.',
      'Adjusted rank correlations are negative in all eight available years, averaging −0.101. Continuous histories start too late to evaluate FY2015 and FY2016.'],
    limits:'We selected firms using FY2020 filings and grouped them using current industry codes. Only five industries are represented. Filing dates cannot prove real-time availability. These correlations do not measure stock returns.'
  },
  zh:{
    status:'美股   /   10-K 原始申报   /   探索性研究',
    title:'美股年报这么多，为什么配不齐两年？',
    answer:'数据库里的旧年报可能已经更新。按原始申报编号回查 SEC 数据后，可以分十年比较现金流与次年盈利。',
    fiscal:'财年',cohort:'固定 185 家公司，看几家能配齐两年数据',
    sources:['数据库 · 最新快照','数据库 · 只限首次发布日期','数据库 · 发布和修订日都限制','SEC · 原始 10-K'],
    legend:'每条横线都代表 185 家公司。配对需要当年现金指标和次年盈利数据。前两行可能含有后来才披露的数字。',
    why:'为什么有差异？',issue:'逐张报表检查发布日期和修订日，均须在次年 5 月 31 日前或当天。修订日晚，不能说明金额一定变了。用 SEC 数据时，我们按原始申报编号和年度取数，次年盈利也按同一规则取。',
    absent:'这批数据库快照中，符合条件的利润表只到 2024 财年，暂时无法配到次年结果。横杠代表缺数据。',
    scope:'SEC 样本中，186 家公司的目录通过核验',
    approach:'最初选了 191 家，5 家的历史目录日期有出入。通过核验的 186 家中，有 1 家在数据库里对应多个编号。只有上面的同公司对照排除了它。',
    metrics:['当年现金指标齐全','配到次年盈利','研发与增长配对'],relationship:'与次年经营结果的排名相关性',
    options:['现金与盈利','研发与增长'],
    definition:['先用经营现金流减去净利润，再除以年末总资产。看它和次年净利润占资产的比例是否相关，调整时控制当期盈利能力和行业差异。',
      '最近三年研发费用从近到远按 1、0.8 和 0.64 加权求和，再除以当年营收。看它和次年营收增速是否相关，调整时控制当年研发费用率和行业差异。'],
    columns:['财年','配对数','原始','调整后'],
    finding:['调整后十年均为正，平均 +0.246。直接比较原始指标时，十年中有九年是负的。结果方向取决于比较条件。',
      '调整后八年均为负，平均 −0.101。2015 和 2016 财年缺少此前连续的研发记录，无法检验。'],
    limits:'这批公司按 2020 财年申报选取，只覆盖五个行业，使用了事后取得的行业代码。申报日期不能证明当时就能取得这些数据。这里检验的是公司经营结果，不能据此推断股票收益。'
  }
};
const get=id=>document.getElementById(id);
const params=new URLSearchParams(location.search);
let year=Number(params.get('year')), index=Number(params.get('study')==='rd'), t, lang;
if (!years.some(row=>row[0]===year)) year=2020;
function node(tag,value) {
  const el=document.createElement(tag);
  if (value!=null) el.textContent=value;
  return el;
}
function choose(y) {
  year=y;
  issueYear(year);
  const url=new URL(location.href);
  url.searchParams.set('year',year);
  url.searchParams.set('study',index?'rd':'cash');
  history.replaceState(null,'',url);
  const row=years.find(r=>r[0]===year);
  get('fiscal').value=get('year-track').value=year;
  get('sources').replaceChildren(...t.sources.map((label,i)=>{
    const entry=node('div'), track=node('i'), fill=node('b'), value=row[i+1];
    if (value!=null) {
      fill.style.width=(100*value/185)+'%';
      track.append(fill);
    }
    entry.append(node('span',label),track,node('strong',value??'—'));
    return entry;
  }));
  get('issue').textContent=row[1]==null?t.absent:t.issue;
  get('metrics').replaceChildren(...[row[5],row[6],row[9]].map((n,i)=>{
    const box=node('div',t.metrics[i]);
    box.append(node('b',n??'—'));
    return box;
  }));
  for (const button of get('annual').querySelectorAll('button')) {
    button.setAttribute('aria-pressed',String(Number(button.value)===year));
  }
}
function showStudy() {
  const format=new Intl.NumberFormat(lang,{minimumFractionDigits:3,maximumFractionDigits:3,signDisplay:'always'});
  const signed=n=>n==null?'—':format.format(n);
  ['cash','rd'].forEach((key,i)=>{
    get(key).textContent=t.options[i];
    get(key).setAttribute('aria-pressed',String(index===i));
    get(key).onclick=()=>{index=i;showStudy()};
  });
  get('definition').textContent=t.definition[index];
  get('finding').textContent=t.finding[index];
  get('columns').replaceChildren(...t.columns.map(v=>node('th',v)));
  get('annual').replaceChildren(...years.map(row=>{
    const [count,raw,adjusted]=row.slice(6+3*index);
    const tr=node('tr'), first=node('th'), button=node('button',row[0]);
    first.scope='row';
    button.value=row[0];
    button.onclick=()=>choose(row[0]);
    first.append(button);
    tr.append(first,node('td',count??'—'));
    for (const v of [raw,adjusted]) {
      const td=node('td'), content=node('span');
      if (v!=null) {
        const track=node('i'), fill=node('b');
        track.className='rho';
        track.setAttribute('aria-hidden','true');
        fill.style.width=Math.abs(v)*50+'%';
        fill.style.marginLeft=50+Math.min(v,0)*50+'%';
        track.append(fill);
        content.append(track);
      }
      content.append(signed(v));
      td.append(content);
      tr.append(td);
    }
    return tr;
  }));
  choose(year);
}
function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=text[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  renderAppearance(lang);
  document.title=t.title+' · Filing Atlas';
  get('switch').textContent=lang==='zh'?'English':'中文';
  get('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  get('fiscal').replaceChildren(...years.map(([y])=>new Option(y,y)));
  get('year-label').textContent=t.fiscal;
  for (const key of ['status','title','answer','cohort','legend','why','scope','approach','relationship','limits']) {
    get(key).textContent=t[key];
  }
  for (const [id,key] of [['atlas-issue','issue'],['methods','vintageMethods'],['compare','cash'],['replicate','java']]) {
    const item=topic(key,lang);
    get(id).href=item.href;
    get(id).textContent=item.name+(item.external?' ↗':' →');
  }
  showStudy();
}
get('fiscal').onchange=get('year-track').oninput=e=>choose(Number(e.target.value));
window.addEventListener('hashchange',render);
render();
