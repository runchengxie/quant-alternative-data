import {years} from './vintage-data.mjs';
import {summary as koreanEarnings} from './kr-model.mjs';
import {caseLink} from './rd-companies.mjs';
import {topic} from './library.mjs';

// Compare one fixed cohort, not the larger SEC-only totals in the next two fields.
export const cohort=185;
export const series=years.map(([year,snapshot,,screened,original])=>({
  year, values:[snapshot,original,screened]
}));
export const featureYear=2020;

export function studyLink(year,lang) {
  return topic('vintage',lang).href.replace('#','?year='+year+'#');
}

export const groups=[
  ['buffettChina','hogCycle','profitSpreads','profitPairs','selection','profitRanks','gross','korea','business','inventory','mix','investing','sales','cashForecast','cashCases','spending','cash','rd','pilot','changes','network','cases'],
  ['issue','rdScreen','japanReview','japan','vintage','exits','coverage','reading','revenueGap','discussion','international','earnings','releases','markets','universe','evidence'],
  ['spreadMethods','profitPairMethods','usPairMethods','selectionMethods','rankMethods','grossMethods','koreaMethods','koreaAnnualMethods','screenMethods','japanReviewMethods','japanMethods','businessMethods','inventoryMethods','inventoryResultsMethods','mixMethods','rdMethods','salesMethods','cashMethods','forecastMethods','jointMethods','methods','exitMethods','discussionMethods','vintageMethods','dateReview','pairMethods','joinMethods','periodMethods','parse','recovery','original','filings','protocol','market','more','reuse','java','setup','backlog']
];

export const copy={
  en:{
    brand:'Quantamental Research',
    title:'Investment research from annual reports',feature:'Investment study   02   ↗',
    section:'Mainland China   /   United States',
    headline:['Does R&D ', 'buy growth?'],
    intro:(a,b)=>`After adjusting for industry and current R&D as a share of sales, the group with higher three-year scores had slower median sales growth the following year. That happened in ${a===5?'all five':a} years in mainland China and ${b} of five in our US sample. Using each year’s own sales nearly erased the rank correlation.`,
    follow:'Next study   /   Is the R&D signal really about sales? →',
    notes:'Research notes',
    accounts:{
      series:'Company accounts   /   Four markets, 2020–25',
      title:'Does less inventory mean more cash?',
      deck:'Lower inventories and receivables added almost $6.6 billion to Lenovo’s operating cash. Falling payables and related items more than offset both gains. Trace all three adjustments in the annual reports.',
      firms:'Read the cash flow statements',
      forecast:'US cash forecasts · Six years, 2,577 company-years and a near tie →',
      caption:'Lenovo · Year to March 2023 · USD million',
      labels:['Inventory','Receivables etc.','Payables etc.','Combined']
    },
    korea:['Korea   /   Profit forecasts','Should we subtract profit first?',
      (gap,cash)=>'Starting with earnings alone, adding cash flow cut the error by '+cash+' points. Adding cash less profit saved '+gap+' points.'],
    cash:['China   /   Profit forecasts','Forecasting profits with cash flow',
      (gain,n)=>'After accounting for valuation and momentum, a cash measure cut mean absolute rank error by '+gain+' percentage points over '+n+' years.'],
    spending:['Japan & Hong Kong   /   Company accounts','Lenovo spent less on R&D. Its ratio rose.',
      'Lenovo’s R&D share rose two years running. Sales fell 8.2% after the first increase and grew 21.5% after the second. Compare the filings.'],
    margin:['China   /   Gross margin','Same gross profit, higher margin',
      'Wannianqing cut both FY2024 revenue and cost by CNY 35.52 million in its next report. What did investors know at each date?'],
    pilot:['Company file   /   Inovance','From development to validation',
      'Inovance moved a linear actuator into validation. We found no confirmed order in either annual report.'],
    network:'Industry research',sector:'Who supplies whom?',
    scope:(n,r,edges)=>'SmartSens buys from TSMC. Follow either company to the disclosure, or explore '+edges+' relationships across '+n+' industries in '+r+' reports.',
    limits:'The network covers selected disclosures and awaits independent review. An unnamed buyer may still be a customer.',
    full:'Explore the network →',cases:'Chip industry cases →',
    previous:'Previous industry',next:'Next industry',
    help:(n,m)=>n+' reports · '+m+' links · Drag to rotate or select a company',
    groups:['Investment research','Data checks & sources','Methods & project'],
    library:'Research library',search:'Search the library',
    disclaimer:'Historical research. The results do not establish tradable returns.',top:'Home ↑'
  },
  zh:{
    brand:'量化基本面研究',
    title:'财报与投资研究',feature:'投资研究　02　↗',section:'沪深 A 股　/　美股',
    headline:['研发投入多，','增长就快吗？'],
    intro:(a,b)=>`扣除行业和当年研发费用率的影响后，三年研发指标较高的一组，次年收入增速的中位数反而更低。2020 至 2024 财年，沪深 A 股${a===5?'年年如此':'有 '+a+' 年如此'}，美股样本中有 ${b} 年出现了这一现象。改用各年的收入做分母后，两地的排名相关性都接近零。`,
    follow:'接着读　/　研发指标反映的是收入放缓吗？ →',
    notes:'研究短文',
    accounts:{
      series:'读财报　/　四地公司，2020 至 2025 年',
      title:'库存少了，现金就多了吗？',
      deck:'联想的存货和应收等项目减少，释放了近 66 亿美元。但应付等项目也在减少。三项合起来，反倒占用了 2.28 亿美元。',
      firms:'查看各公司的现金流',
      forecast:'用美股另外 2,577 条公司年度记录再算，明细和合计几乎打平 →',
      caption:'联想集团 · 截至 2023 年 3 月的一年 · 亿美元',
      labels:['存货','应收等','应付等','三项合计']
    },
    korea:['韩国市场　/　盈利预测','现金流要先减去利润吗？',
      (gap,cash)=>'从只看利润出发，直接加入经营现金流，次年盈利排名平均少错 '+cash+' 个百分点。先减去利润再用差额，少错 '+gap+' 个百分点。'],
    cash:['沪深 A 股　/　盈利预测','现金流能让盈利预测准多少？',
      (gain,n)=>'考虑估值、动量等因素后，再加现金指标，预测次年盈利排名平均少错 '+gain+' 个百分点。我们测了 '+n+' 年。'],
    spending:['日本与香港　/　公司对照','联想少花了研发费，占比却升了',
      '联想的研发费用率连续两年上升。两次上升之后，次年收入一次下降 8.2%，一次增长 21.5%。从年报里看差别。'],
    margin:['沪深 A 股　/　毛利率','毛利没变，毛利率为何高了？',
      '万年青在次年年报里把 2024 年收入和成本各调低了 3,552 万元。沿着四次披露，看看当时能读到哪些数字。'],
    pilot:['公司档案　/　汇川技术','直线执行器进入验证阶段',
      '汇川技术在 2024 年报里把它列为开发项目。一年后进了验证阶段，仍未见客户下单的记录。'],
    network:'产业研究',sector:'谁在给谁供货？',
    scope:(n,r,edges)=>'思特威向台积电采购。点开公司，可以查到这笔采购的年报出处。图谱从 '+r+' 份年报里整理出 '+edges+' 条关系，涉及 '+n+' 个行业。',
    limits:'图谱只呈现部分披露，尚待独立复查。年报未列名，不能据此判断客户流失。',
    full:'打开完整图谱 →',cases:'读半导体案例 →',
    previous:'上一个行业',next:'下一个行业',
    help:(n,m)=>n+' 份年报 · '+m+' 条关系 · 拖动旋转，点公司名查原文',
    groups:['投资与公司研究','数据核对与来源','方法与项目'],
    library:'研究目录',search:'搜索研究目录',
    disclaimer:'研究使用事后取得的历史数据，现有结果不能证明实际交易收益。',top:'回到首页 ↑'
  }
};
export function stories(lang,summary,issue='gross') {
  const t=copy[lang];
  const gain=new Intl.NumberFormat(lang,{minimumFractionDigits:3,maximumFractionDigits:3}).format(summary.gain*100);
  const korea=koreanEarnings({match:'name',year:null});
  const fmt=new Intl.NumberFormat(lang,{minimumFractionDigits:3,maximumFractionDigits:3});
  const last=issue==='growth'?'spending':issue==='inventory'?'margin':'korea';
  return ['pilot','cash',last].map(key=>{
    const [section,title,body]=t[key];
    const text=key==='cash'?body(gain,summary.windows):
      key==='korea'?body(fmt.format(korea.gain),fmt.format(korea.flow_gain)):body;
    const url=key==='pilot'?topic(key,lang).href.replace('#','?project=actuator#'):
      key==='margin'?'reading.html?compare=000789#'+lang:
      key==='spending'?caseLink('lenovo',lang,2024):topic(key,lang).href;
    return {key,section,title,text,url};
  });
}
