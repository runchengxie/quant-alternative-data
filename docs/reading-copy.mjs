export const copy = {
  en:{
    series:'China   /   Reading the accounts', cases:'Choose a filing', fiscal:'FY2024', date:'Filed',
    page:n=>'Original PDF, p. '+n+' ↗', label:'Selected lines', units:['CNY','CNY million'],
    million:'million CNY', billion:'billion CNY',
    topics:{
      '600875':{tab:'Revenue',title:'Two revenue lines in one filing',
        intro:'Dongfang Electric reported both operating revenue and total operating revenue for 2024. The difference is more than a billion yuan. Two lines explain it.',
        labels:['Total operating revenue','Operating revenue','Interest income','Fee and commission income'],
        annotation:'What the total adds',
        note:'Add interest, fees and commissions to operating revenue and the figures reconcile to the cent. A comparison that uses the larger figure for one year and the smaller figure for the next would mix definitions.'},
      '002673':{tab:'Group or parent',title:'One year, two scopes',
        intro:'Western Securities gives two revenue figures for the same year. The group comes first, followed by the parent company. Reading the next column changes the result by over three billion yuan.',
        labels:['Group revenue','Parent revenue'],annotation:'Group less parent',
        note:'For a consolidated series, use the group column. The difference alone cannot tell us what the subsidiaries earned, because consolidation also removes transactions within the group.'},
      '600115':{tab:'Expense signs',title:'Why the brackets matter',
        intro:'China Eastern Airlines reports in millions of yuan. In the group column, the brackets around 343 show an expense deducted from income.',
        labels:['Operating revenue','R&D expense'],annotation:'Deduction as printed',
        note:'An expense database may store the magnitude as a positive number. Preserve the sign in the filing, and explain any conversion in a separate field. This line cannot tell us total R&D investment.'}
    },
    countTitle:(matched,n)=>matched+' of '+n+' revenue gaps matched on a second look',
    population:'An earlier review of 1,894 single-version annual reports left these revenue figures unresolved. A match needs the same amount to the cent and the same actual announcement date on a single Tushare consolidated record.',
    caption:'One mark per filing, grouped by outcome.',
    legend:['Java reader','Direct page reading','Only total revenue matched','Still open'],
    details:[
      'The Java reader checked fiscal year, units and the consolidated column before recording an amount. It had no access to the reference figures.',
      'We read the original pages when text was missing or garbled. OCR helped locate pages. No OCR number entered the check.',
      '45 matches came from the reader and two from direct page readings. Total operating revenue stays separate from operating revenue.',
      'Three filings lacked an explicit consolidated income heading. One had a different actual announcement date. All four remain in the denominator.'
    ],
    guide:'Choose an outcome above to see how we checked it.',
    limit:'This is a development sample selected for earlier failures. Agreement with the November 2026 snapshot cannot establish accuracy on unseen reports or historical availability.',
    otherTitle:'What else was missing?',
    failed:'The previous reader also failed on 70 reports, including 62 of the revenue cases. Each row below covers those same 70. A matching amount with the opposite sign stays separate.',
    columns:['Item','Java','Page','Sign differs','No value¹','Open'],
    fields:{net_profit:'Net profit',rd_expenses:'R&D expense',total_assets:'Assets',total_liabilities:'Liabilities',ocf_net:'Operating cash flow'},
    rd:'¹ The reference had no current consolidated R&D amount in 34 filings. We left those blank. All counts are separate from the earlier benchmark.',
    coverage:'Sample coverage →',method:'Methods & reproduction ↗',baseline:'First comparison ↗'
  },
  zh:{
    series:'A 股　/　读年报', cases:'选择年报案例', fiscal:'2024 财年', date:'公告日',
    page:n=>'年报原件，第 '+n+' 页 ↗', label:'利润表节选',units:['人民币元','人民币百万元'],
    million:'百万元', billion:'亿元',
    topics:{
      '600875':{tab:'两种收入',title:'一个「总」字，差了多少钱？',
        intro:'东方电气 2024 年报里的营业总收入和营业收入写在相邻两行，金额相差 11 亿多元。',
        labels:['营业总收入','营业收入','利息收入','手续费及佣金收入'],annotation:'总收入多出的部分',
        note:'利息收入加上手续费及佣金收入，正好等于这笔差额，精确到分。如果前一年取营业总收入，后一年取营业收入，算出的增速就混进了口径变化。'},
      '002673':{tab:'合并与母公司',title:'同一年的营收，为什么有两列？',
        intro:'西部证券把合并报表和母公司报表并排放在一起。两列都写着本期金额。往右错读一列，营收就会少算 30 多亿元。',
        labels:['营业收入（合并）','营业收入（母公司）'],annotation:'合并数减去母公司数',
        note:'研究整个集团时应读取合并列。合并时还要抵销集团内部的交易，所以不能把这笔差额直接算成子公司的收入。'},
      '600115':{tab:'费用的正负号',title:'括号里的 343 是什么意思？',
        intro:'中国东航用百万元列报。合并利润表里，研发费用一行的 343 带着括号，表示这 3.43 亿元要从收入中扣除。',
        labels:['营业收入（合并）','研发费用（合并）'],annotation:'按原表列示的扣减额',
        note:'有的数据库用正数记录费用大小。核对时先保留报表上的符号，需要换算就另设一列。利润表中的研发费用也不能代表全部研发投入。'}
    },
    countTitle:(matched,n)=>n+' 份待查年报，有 '+matched+' 份对上了营业收入',
    population:'上次核对 1,894 份单版本年报时，这批营业收入仍有疑问。我们要求金额精确到分，原件公告日期也要和同一条 Tushare 合并报表记录的实际公告日一致。',
    caption:'每格代表一份年报，按核对结果分组。',
    legend:['Java 提取相符','查看原页后相符','只对上营业总收入','仍待核对'],
    details:[
      'Java 先读财年、计量单位和合并列，再记录金额。提取时看不到参考数据。',
      '这些报表没有可用文字或出现乱码。我们直接看原页核对金额，OCR 只用来找页码。',
      '程序提取了 45 份，查原页又找到 2 份。营业总收入单列，营业收入仍留空。',
      '3 份利润表的表头没有明确写出合并口径。另有 1 份实际公告日期不符。4 份都保留在分母里。'
    ],
    guide:'点选上方任一分类，查看核对依据。',
    limit:'这批开发样本专门挑了上次没读清的年报。与 2026 年 11 月快照相符，不能说明新样本的准确率，也不能证明当时就能拿到这些数字。',
    otherTitle:'另外五个数字读出来了吗？',
    failed:'上次核对三张报表时，工具没能读出 70 份年报。其中 62 份也在上面的营收样本里。下表每行都统计这 70 份。金额相同但符号相反的记录单列。',
    columns:['项目','Java','查原页','反号','缺值¹','待查'],
    fields:{net_profit:'合并净利润',rd_expenses:'研发费用',total_assets:'总资产',total_liabilities:'总负债',ocf_net:'经营现金流净额'},
    rd:'¹ 参考记录有 34 份缺少当期合并研发费用，保留为空。以上复核结果单独统计，原先的对照结果不变。',
    coverage:'查看数据覆盖 →',method:'核对方法与复现步骤 ↗',baseline:'首次对照结果 ↗'
  }
};
