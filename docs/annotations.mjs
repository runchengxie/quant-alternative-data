import {topic} from './library.mjs';

const notes={
  'rd-screen':['answer','screenMethods','Each report counts once. An expense label can appear even when the firm discloses no individual projects.','每份报告只算一次。年报里写了研发费用，未必列出具体项目。'],
  'jp-ledger':['answer','japanMethods','Use Japan time and the submission date of the annual report. A company may have already announced results. No returns tested.','使用日本当地的年报提交时间。公司可能更早公布过业绩。这里没有检验股票回报。'],
  'kr-cash':['answer','koreaMethods','Later copies of ten annual files per statement. Measure earnings after subtracting the industry mean rank. No price returns.','每类报表有十个年度文件，取自事后整理的档案。排名扣除同行平均名次，没有检验股价回报。'],
  'business-mix':['answer','businessMethods','One issuer. FY2023 is a revised comparative from the FY2024 accounts. Gross profit equals revenue less cost of sales.','只看新动力一家公司。2023 年取自 2024 年报调整后的比较数。营业收入减去营业成本就是毛利。'],
  'profit-ranks':['answer','rankMethods','One place per five firms within each industry. Both lists keep their original members if a later result is missing. No share prices enter the comparison.','同行每五家公司给一个名额。次年结果缺失的公司保留原来的名额。这次只看盈利排名，未检验股价回报。'],
  'gross-profit':['answer','grossMethods','Both forecasts use FY2024 closing assets. Only the outcome uses FY2025 accounts. One year of comparisons cannot establish a return premium.','两个预测都除以 2024 年末合并资产。2025 年报用来检验预测。只比较了一年，无法据此判断股票回报。'],
  'inventory-mix':['answer','mixMethods','Five manufacturers. Compare changes within one company at a time. We chose the breakdown after seeing the sales outcomes.','五家制造企业各自与上一年比较。先看过收入结果，再拆库存分项，结论有待另取样本检验。'],
  inventory:['answer','inventoryMethods','Five selected companies, fiscal years ending in 2018–25. When the report appeared, the following year had already begun.','选取五家公司的 40 份年报，财年结束于 2018 至 2025 年。年报发布时，下一财年已经开始。'],
  'cash-forecast':['answer','forecastMethods','Both markets use the same test. Their reporting scopes and companies differ. A smaller error does not establish a higher stock return.','两地用同一套检验方法，公司的构成和披露范围不同。预测误差小，不代表股票回报高。'],
  cash:['answer','cashMethods','Each chart uses one company’s reporting currency and fiscal year. A positive adjustment adds to operating cash.','每张图按一家公司的财年和原币种计算。正调整表示这一项增加经营现金流。'],
  discussion:['answer','discussionMethods','We compare the text between two headings. A missed heading leaves a blank. A detected change can come from tables or a template.','只比较两个标题之间的文字。标题没找到，变化值就留空。表格和模板也会影响得分。'],
  sales:['answer','salesMethods','Five annual comparisons. We can test forecasts in just the last three. Every company in the sample has reported R&D data.','五个财年都能比较排名，只有末三年能检查预测。样本仍要求公司有研发数据。'],
  growth:['answer','rdMethods','Five fiscal years per market. We compare companies within each market. The bars measure sales growth.','每个市场各看五年，分组和排名都在当地完成。柱子表示收入增速，不能拿来估算股票回报。'],
  spending:['answer','rdMethods','Eight selected companies. Compare figures published that year with later tables. The next year’s sales are shown only in hindsight.','只看选定的八家公司。可在当年报告和历史对照之间切换。次年收入仅供回看。'],
  vintages:['answer','vintageMethods','The comparison fixes 185 issuers. The separate SEC study includes one additional issuer.','两种来源对照时固定 185 家公司。单看 SEC 申报时多一家。'],
  decade:['answer','methods','Ten years of structured financials do not imply ten complete years of original PDFs.','十年研究使用结构化财务数据。年报原件仍有年份缺失。'],
  exits:['answer','exitMethods','An exchange notice can explain a missing quote. Settlement proceeds require separate evidence.','公告能解释为什么没有报价。股东实际收到多少钱，还需另查。'],
  reading:['standfirst','recovery','Use the units and reporting scope printed on the cited page before comparing figures.','先核对所引原页的金额单位和合并范围，再比较数字。'],
  revenuePairs:['standfirst','pairMethods','The figures cover FY2024. A screen in 2025 could use the original figures only after publication.','比较的都是 2024 财年。在 2025 年做筛选时，只能用当时已经披露的原报数字。'],
  projects:['lead','protocol','A change in project status alone cannot confirm a customer order.','研发项目进入验证阶段，仍需订单或合同才能确认采购。'],
  changes:['lead','filings','Changes in wording can also reflect a new template. Compare the passages in context.','模板变化也会改变文本相似度。判断业务变化前应对照上下文。'],
  industry:['lead','evidence','Read the direction of supply carefully. A named chipmaker may supply the reporting company.','核对供货方向时要看清谁在采购。年报里提到的芯片厂也可能是供应商。']
};

export function annotate(lang){
  const page=location.pathname.split('/').pop().split('.')[0];
  const key=page==='reading'&&new URLSearchParams(location.search).get('compare')==='000789'?'revenuePairs':page;
  if(!Object.hasOwn(notes,key))return;
  const [id,ref,en,zh]=notes[key], lead=document.getElementById(id);
  let aside=document.getElementById('margin-note');
  if(!aside){
    const row=document.createElement('div');
    row.className='article-opening';
    aside=document.createElement('aside');
    aside.id='margin-note';
    lead.before(row);
    row.append(lead,aside);
    document.querySelector('main').classList.add('research-note');
  }
  const label=document.createElement('b'), link=document.createElement('a');
  label.textContent=lang==='zh'?'读图与口径':'Reading the data';
  const source=topic(ref,lang);
  link.href=source.href;
  link.textContent=source.name+' ↗';
  aside.replaceChildren(label,lang==='zh'?zh:en,link);
}

export function issueYear(year){
  const link=document.getElementById('atlas-issue');
  if(!link)return;
  const url=new URL(link.href);
  url.searchParams.set('year',year);
  link.href=url.href;
}
