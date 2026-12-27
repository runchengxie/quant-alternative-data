import {years} from './vintage-data.mjs';
import {select} from './exit-model.mjs';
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
  ['issue','cash','rd','exits','pilot','changes','network','cases'],
  ['coverage','reading','vintage','international','earnings','releases','markets','universe','evidence'],
  ['methods','exitMethods','vintageMethods','dateReview','parse','recovery','original','filings','protocol','market','more','reuse','java','setup','backlog']
];

export const copy={
  en:{
    title:'Annual report research', section:'United States   /   Reporting dates',
    headline:'A new date on an old filing',
    intro:(n,original)=>'We tried to pair cash measures for FY2020 with earnings a year later. Screening both publication and revision dates in the financial database left us with zero matches among '+n+' US companies. Original SEC filings gave us '+original+'.',
    measure:'Companies with both years of data',unit:n=>'Out of '+n,
    keys:['Database · latest','SEC originals','Database · both dates'],
    year:y=>'FY'+y, missing:'Unavailable', shortMissing:'—',
    instruction:'Choose a fiscal year. * The database lacks FY2025 earnings for the FY2024 pairs.',
    read:y=>'Read the FY'+y+' comparison →',
    notes:'Research notes',
    cash:['China   /   Profit forecasts','Forecasting profits with cash flow',
      (gain,n)=>'Adding a cash measure reduced mean absolute error in next year’s profit rank by '+gain+' percentage points over '+n+' years. This was an exploratory test.'],
    exits:['China   /   Market data','When a price goes missing',
      (a,b)=>'Trading halts explained all '+a.total+' gaps in June 2018. In June 2025, '+b.causes[2]+' of '+b.total+' gaps were stocks that had already delisted.'],
    pilot:['Company file   /   Inovance','From development to validation',
      'Inovance moved a linear actuator into validation. We found no confirmed order in either annual report.'],
    network:'Industry research',sector:'Who supplies whom?',
    scope:(n,r,edges)=>'SmartSens buys from TSMC. Follow either company to the disclosure, or explore '+edges+' relationships across '+n+' industries in '+r+' reports.',
    limits:'The network covers selected disclosures and awaits independent review. An unnamed buyer may still be a customer.',
    full:'Explore the network →',cases:'Chip industry cases →',
    previous:'Previous industry',next:'Next industry',
    help:(n,m)=>n+' reports · '+m+' links · Drag to rotate or select a company',
    groups:['Company research','Markets & evidence','Methods & project'],
    library:'Research library',search:'Search the library',
    disclaimer:'Historical research. The results do not establish tradable returns.',top:'Home ↑'
  },
  zh:{
    title:'财报研究',section:'美股研究　/　披露日期',
    headline:'旧年报里的新日期',
    intro:(n,original)=>'我们选了 '+n+' 家美股公司，对照 2020 财年的现金指标和次年盈利。按数据库记录的发布日期和修订日筛选，一家也配不齐。回查 SEC 原始申报，能配齐 '+original+' 家。',
    measure:'能配齐两年数据的公司',unit:n=>'共 '+n+' 家',
    keys:['数据库最新快照','SEC 原始申报','数据库限制发布和修订日期'],
    year:y=>y+' 财年',missing:'暂无数据',shortMissing:'—',
    instruction:'点选财年查看。* 这批数据库快照缺少 2025 财年的盈利数据。',
    read:y=>'查看 '+y+' 财年对照 →',
    notes:'研究短文',
    cash:['沪深 A 股　/　盈利预测','现金流能让盈利预测准多少？',
      (gain,n)=>'加入现金指标后，模型对次年盈利排名的平均绝对误差降低了 '+gain+' 个百分点。这项探索性检验覆盖 '+n+' 年。'],
    exits:['沪深 A 股　/　行情核对','停牌和退市留下的空白',
      (a,b)=>'2018 年 6 月的 '+a.total+' 次缺价全是因为停牌。到了 2025 年 6 月，'+b.total+' 次缺价里有 '+b.causes[2]+' 次是因为股票已经退市。'],
    pilot:['公司档案　/　汇川技术','直线执行器进入验证阶段',
      '汇川技术在 2024 年报里把它列为开发项目。一年后进了验证阶段，仍未见客户下单的记录。'],
    network:'产业研究',sector:'谁在给谁供货？',
    scope:(n,r,edges)=>'思特威向台积电采购。点开公司，可以查到这笔采购的年报出处。图谱从 '+r+' 份年报里整理出 '+edges+' 条关系，涉及 '+n+' 个行业。',
    limits:'图谱只呈现部分披露，尚待独立复查。年报未列名，不能据此判断客户流失。',
    full:'打开完整图谱 →',cases:'读半导体案例 →',
    previous:'上一个行业',next:'下一个行业',
    help:(n,m)=>n+' 份年报 · '+m+' 条关系 · 拖动旋转，点公司名查原文',
    groups:['公司研究','市场与数据','方法与项目'],
    library:'研究目录',search:'搜索研究目录',
    disclaimer:'研究使用事后取得的历史数据，现有结果不能证明实际交易收益。',top:'回到首页 ↑'
  }
};
export function stories(lang,summary) {
  const t=copy[lang];
  const gain=new Intl.NumberFormat(lang,{minimumFractionDigits:3,maximumFractionDigits:3}).format(summary.gain*100);
  return ['pilot','cash','exits'].map(key=>{
    const [section,title,body]=t[key];
    const text=key==='cash'?body(gain,summary.windows):
      key==='exits'?body(select(20180601),select(20250603)):body;
    const page=topic(key,lang);
    const url=key==='pilot'?page.href.replace('#','?project=actuator#'):page.href;
    return {key,section,title,text,url};
  });
}
