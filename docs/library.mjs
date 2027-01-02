import {notices, noticeLink, terms as noticeTerms} from './notice-model.mjs';
import {reports as readings, articleLink} from './reading-model.mjs';
import {comparisons,compareLink} from './comparatives.mjs';
import {copy as readingText} from './reading-copy.mjs';
import * as semiconductor from './galaxy-model.mjs';
import {network, sectors} from './sector-reports.mjs';
import {caseLink,companies,issuerName,manufacturers,inventoryLink} from './rd-companies.mjs';
import {issuers,cashLink,companyYear} from './cash-model.mjs';
import {pairs as discussions,discussionLink} from './discussion-pages.mjs';

// One directory serves navigation, the homepage, search and the interactive graph.
export const industries = [
  {id:'chips', en:'Semiconductors', zh:'半导体', view:semiconductor},
  ...sectors.map(s=>({id:s.id,en:s.en,zh:s.zh,view:network(s)}))
];

export const library = {
  overview: ['index.html', 'Overview', '首页', 'home'],
  buffettChina: ['buffett-in-china.html','Buffett in China','巴菲特在中国','合伙人 北交所 青矩技术 同力股份 吉林敖东 洪城环境 中山公用 920208 920599 000623 600461 000685 Buffett partnership'],
  hogCycle: ['hog-cycle.html','Through the hog cycle','穿越猪周期','双汇 牧原 温氏 海大 生猪 业绩预告 对冲 Shuanghui Muyuan Haid Wens hedging earnings T+1'],
  investing: ['growth.html','Investment research','投资研究','研发 成长 估值 增长 历史投入 交易信号 中美 A股 美股 投资逻辑 signal valuation growth innovation'],
  inventory: ['inventory.html','Inventory, sales and gross margin','库存、销售与毛利率','存货 备货 库存天数 业绩公告 决算短信 收入 毛利率 日股 港股 Japan Hong Kong results announcement inventory days costs sales margin'],
  mix: ['inventory-mix.html','What filled the warehouse?','仓库里多的是零件，还是成品？','库存构成 存货减值 成品 原材料 备货 供货 爱德万测试 在手订单 inventory mix orders backlog'],
  gross: ['gross-profit.html','Does main-business profit forecast next year better?','只看主营，能把明年毛利猜得更准吗？','主营毛利 其他业务毛利 毛利预测 盈利持续性 毛利与资产之比 A股 gross profit forecast core profitability persistence within-industry ranks'],
  grossMethods: ['gross-profit','Two gross profit forecasts, one sample','毛利预测的样本与算法','毛利 样本 分组 误差 数据原件 paired forecast error'],
  business: ['business-mix.html','How much gross profit came from other operations?','其他业务贡献了多少毛利？','新动力 300152 雄安 锅炉 毛利率 毛利与总资产 盈利能力 其他业务 产品占比 Xiong’an New Power gross profitability assets core margin'],
  businessMethods: ['business-mix','Gross profit by business line','主营与其他业务原页','财报复算 数据口径 profitability source calculation'],
  mixMethods: ['inventory-mix','Inventory notes and orders','存货分项和订单原页','库存构成复算 分部 费用 write-down inventory change'],
  inventoryMethods: ['inventory','Inventory sources and calculations','存货出处和算法','存货口径 会计政策 期初期末 平均库存 inventory turnover policy'],
  inventoryResultsMethods: ['inventory-results','Inventory in results announcements','从业绩公告复算库存变化','决算短信 库存 备货 提前 公告 日期 日股 港股 inventory release dates earnings Japan Hong Kong'],
  spending: ['spending.html','Japan and Hong Kong R&D','日股与港股的研发账','日股 港股 日本 香港 研发投入 财报比较 Japan HK casebook'],
  issue: ['issue.html','The filing dates issue','财报版本专题','研究专题 封面 目录 版本 旧年报里的新日期 annual report magazine old filing'],
  cash: ['decade.html', 'Fundamentals', '十年研究', 'cash flow profitability roa 现金流 基本面 盈利 A股'],
  cashCases: ['cash.html','Inventory and operating cash','库存和经营现金流','现金流拆解 存货 应收 应付 营运资金 现金转化 inventory working capital'],
  cashMethods: ['cash-accounts','Sources for cash flow adjustments','核对现金流分项和原页','cash sources 现金流分项 单位 递延所得税'],
  cashForecast: ['cash-forecast.html','Forecasting next year’s operating cash','预测次年经营现金流','预测现金流 现金流预测 营运资金 加总 合计 存货 应收 应付 拆开 美国 沪深 排名 误差 美股 复验 明细 cash forecast working capital prediction inventory US replication SEC 10-K 2577 联合申报 shared accession 2579'],
  selection: ['rd-selection.html','How a heading changes the stock list','年报里多找一行表头，选股名单怎么变了？','选股 表头 研发费用 沪深名额 行业 110 221 销售增长 营收 名单 R&D heading screen list growth ranking Shanghai Shenzhen'],
  selectionMethods: ['rd-selection','How we keep scores and industry places fixed','研发选股名单和名额的复算方法','Java 排名误差 研发费用 名额 配额 交易所 firm selection quota audit error'],
  rdScreen: ['rd-screen.html','Who gets through an R&D screen?','读研发项目，会漏掉哪些公司？','研发项目 研发投入 研发费用 年报 表格 表头 模板 偏差 沪深 上交所 深交所 科创板 项目目的 R&D project tables screen 12474 12,474'],
  screenMethods: ['rd-screen','How we find R&D tables and select reports for review','研发项目表的定位和抽查方法','Java PDF 研发 年报 复核 抽样 历史行业 header evidence stratified sampling'],
  japanReview: ['jp-reviews.html','Which Japanese reports would you check first?','日本年报只查一成，先查哪些？','优先顺序 日本 日股 更正 时间 抽查 迟交 复核 EDINET amendments Japan delay probability Brier'],
  japanReviewMethods: ['jp-reviews','How we assigned review places','日本年报复核名单和概率复算','日本 日股 更正 申报 复核 优先级 Java scikit-learn Brier Japan amendments timing check'],
  japan: ['jp-ledger.html','Japan’s June 30 filings','日本年报，开盘时哪些还没交？','日本 日股 年报 截止日 时点 开盘 收盘 更正 财年 回测 日本語 EDINET Japan 90 days June 30 March annual filings Tokyo'],
  japanMethods: ['jp-ledger','Checking Japan’s filing dates','日本申报日期与年报读数核对','日本 日股 EDINET Java 申报 更正 Japan source timing dates XBRL'],
  korea: ['kr-cash.html','How much does cash tell us about earnings in Korea?','韩国公司，看现金流能把盈利猜准多少？','韩国 韩股 韩企 现金流 盈利 利润 差额 预测 流失 样本 误差 Korea earnings quality cash flow DART KOSPI KOSDAQ missing 年报类型 标签 annual label'],
  koreaAnnualMethods: ['kr-annual','When a Korean annual report loses its label','韩国年报的哪一栏没写报表类型？','韩国 5525 4089 年报类型 标签 预测 样本 KOSDAQ DART Korean annual label earnings'],
  koreaMethods: ['kr-cash','Korean sample and rank forecasts','韩国盈利预测的样本和算法','韩国 韩股 经营现金流 算法 检验 Korea DART sample methods'],
  profitPairs: ['profit-pairs.html','When profits are close, does cash break the tie?','利润差不多，看现金流吗？','反超 同行 配对 经营现金流 资产 利润率 盈利 选股 美股 沪深 A 股 韩国 peers matching pairs cash flow earnings'],
  profitSpreads: ['profit-spreads.html','Which peer slips into a loss?','哪家更容易转亏？','转亏 亏损 现金流 同行 配对 盈利 差距 三地 经营现金流 losses peers earnings risk'],
  spreadMethods: ['profit-spreads','Measuring earnings gaps and loss rates','盈利差距和转亏率怎么算？','转亏 极端值 分母 盈利差距 净领先 缺失 losses paired margins bounds'],
  usPairMethods: ['us-pair-gaps','Why US peers lack earnings results','为什么美股同行缺少次年盈利？','美股 年报 迟交 登记 上市 缺失 核对 通知 10-K SEC filings matched pairs missing outcomes Form 15 Form 25'],
  profitPairMethods: ['profit-pairs','How we paired industry peers','同行配对和缺失结果的算法','行业 配对 Java 现金流 同行 最优匹配 matching missing earnings sensitivity'],
  profitRanks: ['profit-ranks.html','Better forecasts, better picks?','预测更准，选得更好吗？','经营现金流 盈利排名 选股 行业 前五分之一 入选组 缺失结果 沪深 A股 美股 韩国 portfolio selection top fifth operating cash profitability rank prediction China US Korea'],
  rankMethods: ['profit-ranks','How we compared the top fifth in three markets','三地盈利排名的算法与缺失处理','行业配额 并列名次 上下界 预测误差 tied ranks missing outcomes bounds'],
  forecastMethods: ['cash-forecast','Operating cash forecast methods','复算现金流预测','现金流预测方法 稳健性 样本 日期 训练年 cash forecast methods training regression'],
  jointMethods: ['sec-joint','How shared 10-K numbers affect a cash forecast','联合申报怎样影响美股现金流预测？','联合申报 共用编号 历史目录 美股 现金流 训练年 共同申报 2579 422 10-K SEC joint issuers shared accessions cash flows'],
  exits: ['exits.html','Missing prices','到期缺价','delisting suspension exit quote 涨跌停 停牌 退市 现金选择权 换股 确权 公告 转让'],
  exitMethods: ['exit-evidence','Exit dates and evidence','缺价核对与公告出处','qualifying close 退市整理 复牌'],
  vintage: ['vintages.html','US filings by year','美股年报版本','EdgarTools SEC 10-K 财报 时点 财报数据库 版本'],
  rd: ['decade.html?study=rd', 'R&D and growth', '研发与增长', 'R&D investment 研发费用 A股 营收'],
  sales: ['sales.html','R&D or slowing sales?','研发还是收入放缓？','收入放缓 收入对照 预测误差 研发预测 信号反证 sales control forecast rank error'],
  network: ['galaxy.html', 'Supply network', '产业图谱', 'suppliers chain galaxy 3D 客户 供应链 历年披露 产业关系'],
  cases: ['industry.html', 'Chip industry cases', '半导体案例', '采购 供货 关系 case notes'],
  coverage: ['coverage.html', 'Coverage', '数据覆盖', '12642 1184 299 812 950 11458 11457 10000 1457 1458 PDFs decade 十年原件 五年 缺口 样本 营收 版本 年报 结构化数据'],
  dateReview: ['filing-review','Filing dates and issuers','核对公告日期和公司主体','BSE Beijing 北交所 日期差异 301396 601992 600463 300085 退市换码 宏景科技 空港股份'],
  pilot: ['projects.html', 'R&D project tracker', '研发项目跟踪', '100 汇川技术 Inovance 项目进展 验证'],
  discussion: ['discussion.html','Changes in management commentary','管理层讨论改了多少','MD&A A7 管理层讨论与分析 经营情况讨论与分析 隐去数字 年报模板 text masking disclosure'],
  discussionMethods: ['discussion','How we compare report sections','年报章节核对方法','A7 复算 Java 版面 三字符 Jaccard comparison chapters'],
  changes: ['changes.html', 'Annual changes', '年报变化', '文本 相似度 text factor 词频 因子定义'],
  markets: ['markets', 'Six markets and sources', '六市场与数据来源', '中国台湾 韩国 日本 Japan Taiwan Korea 港股 美股'],
  international: ['international', 'Cash flow across markets', '跨市场比较现金流', '财报数据库 韩国 港股 美股 Korea US HK 腾讯 中芯国际 SEC 10-K 财报版本'],
  vintageMethods: ['us-vintages','US dates and methods','美股取数与复算方法','Java Python 时间窗口 10-K'],
  releases: ['event-study','Earnings at the first open','业绩公告在首次开盘时的可用性','R3 event study release timing clocks NASDAQ 半导体 首次开盘 时点 回执'],
  earnings: ['us1','US earnings releases', '美股业绩公告', 'Intel AMD 美股 英特尔'],
  methods: ['decade','Fundamental tests', '基本面研究方法', 'cash ROA 研发 预测 因子 经营结果 controls'],
  salesMethods: ['sales-control','Methods for sales history and forecasts','收入对照和预测算法','sales control ridge rank error 收入路径 排名误差'],
  rdMethods: ['rd-markets','R&D comparison methods','研发与增长的检验方法','annual expenses rank correlation 无形资产 研发费用率 口径 投资检验'],
  universe: ['universe','Historical universes', '历史股票池', 'A股 上市 退市 universe'],
  filings: ['filings','Filing index', '公告索引', 'SEC 巨潮 cninfo XBRL'],
  reading: ['reading.html','Reading a filing','读年报','Operating revenue total 营业总收入 营业收入 合并 费用 正负号 括号'],
  revenueGap: ['reading.html?compare=000789&pages=annual','When last year’s revenue changes','年报里的上年收入变了吗？','营业收入 885 950 37 上年数 年度表头 年报差异 missing pairs report revisions'],
  pairMethods: ['revenue-pairs','Checking revenue across reports','跨年核对营业收入','779 950 263 31 两年比较数 Java 财年 adjustment'],
  joinMethods: ['revenue-continuations','Revenue across page breaks','跨页年报与披露日核对','合并利润表 读数冲突 跨页 原报 参考日期 Java PDFBox Poppler'],
  periodMethods: ['revenue-periods','Missing revenue comparisons','未读全的年报会影响结论吗？','885 873 本期 上期 年度表头 营业收入 缺失 上下限 PDFBox annual disclosure bounds'],
  recovery: ['statement-recovery','Second pass on statements','重查报表缺口','Java 结构化数据 报表核对 OCR 原件 研发费用'],
  parse: ['parser-benchmark','Statement checks', '三表核对', '解析 PDF 资产负债表 现金流量表 结构化数据'],
  original: ['research-panel', 'Coverage audit', '年报覆盖复算', '样本 年报 口径'],
  evidence: ['x1', 'Network sources', '产业关系出处', 'X1 网络 关系 证据'],
  protocol: ['cn1','Independent review', '盲审流程', 'CN1 holdout'],
  market: ['market-baselines','Market benchmarks','行情基准','市场比较'],
  more: ['directions','Research questions','研究方向','A股 map'],
  reuse: ['reuse','Libraries and sources','开源工具与参考资料','开源 工具 源码'],
  java: ['java-audit','Java filing audit','Java 年报校验','JDK Maven'],
  backlog: ['todo','Research backlog','研究待办','roadmap TODO progress 进度 验收'],
  setup: ['getting-started','Run the examples','运行示例','Python install 快速开始']
};
export const repo = 'https://github.com/runchengxie/quant-fundamental-research';
export function topic(key, lang) {
  const [target, en, zh, tags] = library[key];
  const external = !target.includes('.html');
  const href = external ? repo+'/blob/main/docs/'+target+(lang==='zh'?'.zh-CN':'')+'.md' : target+'#'+lang;
  return {key, name:lang==='zh'?zh:en, href, external, terms:[en,zh,tags]};
}
export function mapLink(id, lang, name) {
  const params = new URLSearchParams({sector:id});
  if (name) params.set('company', name);
  return 'galaxy.html?'+params+'#'+lang;
}

const clean=s=>s.toLowerCase().normalize('NFKC').replace(/[\s.&·-]+/g,'');
export function findTopics(query, lang) {
  const entries = Object.keys(library).map(key=>topic(key,lang));
  for(const [id,[code,en,zh,aliases]] of Object.entries(companies)) {
    entries.push({name:code+' · '+issuerName(id,lang),group:topic('spending',lang).name,
      terms:[code,en,zh,aliases,code.length===4?'Japan 日股 日本':'Hong Kong 港股 香港'],
      href:caseLink(id,lang)});
    if(manufacturers.includes(id))entries.push({
      name:code+' · '+issuerName(id,lang),group:topic('inventory',lang).name,
      terms:[code,en,zh,aliases,'inventory sales margin annual',code.length===4?'Japan 日股 日本':'Hong Kong 港股 香港','库存 存货 收入 毛利率'],
      href:inventoryLink(id,lang)
    });
  }
  for (const [code,en,zh] of [
    ['002249','Five years of sales','五年营收'],['300503','Restatement','前期差错更正'],
    ['000926','Hubei Fuxing · Quarterly cash correction','福星股份 · 季度现金流更正']
  ]) {
    entries.push({name:code+' · '+(lang==='zh'?zh:en),group:topic('coverage',lang).name,
      terms:[code,en,zh],href:'coverage.html?code='+code+'#'+lang});
  }
  for(const r of notices) {
    entries.push({name:r.issuer+' · '+r.symbol, group:lang==='zh'?'退市公告':'Delisting documents',
      terms:noticeTerms(r),href:noticeLink(r,lang)});
  }
  for(const pair of discussions) {
    entries.push({name:pair[lang]+' · '+pair.code,group:topic('discussion',lang).name,
      terms:[pair.en,pair.zh,pair.code,'A7 MD&A 管理层讨论 年报'],href:discussionLink({pair},lang)});
  }
  for (const r of comparisons) {
    const title=l=>readingText[l].history.items[r.id].name;
    entries.push({name:title(lang)+' · '+r.code,group:readingText[lang].history.tab,
      terms:[title('en'),title('zh'),r.code,...(r.steps?['000789 gross margin coal net 毛利率 煤炭 净额法 17.44']:[])],href:compareLink(r,lang)});
  }
  for (const r of readings) {
    entries.push({name:r[lang]+' · '+r.code, group:topic('reading',lang).name,
      terms:[r.zh,r.en,r.code],href:articleLink(r.code,lang)});
  }
  for (const [id,[code,en,zh,aliases]] of Object.entries(issuers)){
    entries.push({name:(lang==='zh'?zh:en)+' · '+code,group:topic('cashCases',lang).name,
      terms:[code,en,zh,aliases,'cash flow inventory 现金流 库存 存货 应收 应付'],
      href:cashLink(id,companyYear[id],lang)});
  }
  for (const [id,en,zh] of [['motor','Frameless motor','高功率密度无框电机'],
    ['actuator','Linear actuator','直线执行器'],['reducer','Micro planetary reducer','微型行星减速器']]) {
    entries.push({name:lang==='zh'?zh:en,group:lang==='zh'?'汇川技术':'Inovance',
      terms:[en,zh,'Inovance','汇川技术','300124'],href:'projects.html?project='+id+'#'+lang});
  }
  for (const s of industries) {
    entries.push({name:s[lang], terms:[s.zh,s.en], href:mapLink(s.id,lang), group:topic('network',lang).name});
    for (const n of s.view.nodes) {
      const code = /^\d{6}$/.test(n.id) ? n.id : '';
      const extra = ({tsmc:'2330',umc:'2303 联电 台联电 聯電',smic:'688981 00981',sk:'000660',samsung:'005930'})[n.id] || '';
      entries.push({name:n[lang]+(code?' · '+code:''), group:s[lang],
        href:mapLink(s.id,lang,n.id), terms:[n.en,n.zh,code,extra,s.zh,s.en]});
    }
  }
  const words=query.trim().split(/\s+/).map(clean).filter(Boolean);
  if (!words.length) return entries.slice(1,11);
  const score=({terms})=>{
    const fields=terms.map(clean);
    if (!words.every(q=>fields.some(t=>t.includes(q)))) return 0;
    if (fields.slice(0,2).some(t=>t===clean(query))) return 3;
    return fields.slice(0,2).some(t=>t.startsWith(words[0])) ? 2 : 1;
  };
  return entries.filter(score).sort((a,b)=>score(b)-score(a));
}
