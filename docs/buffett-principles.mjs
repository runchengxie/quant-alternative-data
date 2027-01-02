// Research priorities, not portfolio allocations. Each entry pairs English and Chinese.
export const priorities = [
  [20, 'Price and margin of safety', '估值与安全边际', 'Does a conservative value still exceed price?', '按保守情景估值，还剩多少折价？'],
  [15, 'Earnings quality', '盈利质量', 'Remove disposals, subsidies and one-off gains.', '剔除处置、补助等一次性收益后，还赚多少？'],
  [15, 'Cash generation', '现金创造能力', 'Deduct upkeep and examine customer and supplier terms.', '补足必要更新，恢复正常账期，还剩多少现金？'],
  [10, 'Understandability', '业务可理解性', 'Who pays, why do they return and who can raise prices?', '谁付款，为什么复购，谁有权涨价？'],
  [15, 'Forecast dependence', '对预测的依赖', 'Stress flat volumes and lower margins.', '销量不增、毛利率下降，还能过关吗？'],
  [15, 'Minority returns', '少数股东回报', 'Trace dividends, actual cancellations and retained capital.', '追到分红到账、实际注销和留存资金去向。'],
  [5, 'Market attention', '市场关注度', 'Is there a missed fact or simply little trading?', '别人漏读了哪个事实，还是仅仅成交少？'],
  [5, 'Financial resilience', '财务安全', 'Check maturities, guarantees and restricted assets.', '到期债务、担保和受限资产会迫使公司融资吗？']
];

export const readings = [
  {
    en: ['Can we value it without a forecast?',
      'In his 1996 letter Buffett asks investors to know the limits of what they can value. In 2008 he distinguished owning several drugmakers from predicting a single blockbuster. Keep Deyuan’s research costs and give unapproved drugs no upside. For Aodong, start with dividends on securities. The same industry label hides different questions.'],
    zh: ['能看懂产品，就能估值吗？',
      '巴菲特在 1996 年股东信里谈到判断能力的边界。2008 年谈制药时，他把持有一组药企和押中一款畅销药分开。对德源，保留研发支出，先把未获批新药的贡献设为零。对敖东，先查证券股息。两家都做药，需要判断的事却不同。'],
    links: [['1996','https://www.berkshirehathaway.com/letters/1996.html'],['2008','https://warren-buffett-archive.vercel.app/doc/2008-berkshire-hathaway-annual-meeting']]
  },
  {
    en: ['Can a discount survive the wait?',
      'Walter Schloss starts with assets and debt. Buffett’s 1989 retrospective asks how much value a weak business consumes while you wait. At Yingtai, test the resale value of specialized plant after remediation. At Lutai, see whether buyers capture the savings on each new loom.'],
    zh: ['折价能撑到兑现那天吗？',
      '施洛斯习惯先看资产和债务。巴菲特在 1989 年回顾早期投资时，追问经营不佳的企业在等待期间会消耗多少价值。看颖泰生物，先问专用设备扣掉环保处置费后能卖多少。看鲁泰，先查织机更新节省的钱有多少通过降价给了客户。'],
    links: [['Walter Schloss · 1994','https://www.valueinvesting.de/wp-content/uploads/walter-schloss-investing-lessons.pdf'],['Buffett · 1989','https://www.berkshirehathaway.com/letters/1989.html']]
  },
  {
    en: ['Does a later rally prove a sale was wrong?',
      'John Huber revisits Disney by comparing the long-term return with what Berkshire could earn elsewhere. That is a useful question, but Berkshire’s later record cannot identify the replacement actually available at the time. Before selling a small manufacturer, record the alternative, costs and cash return on that date.'],
    zh: ['卖掉以后大涨，就一定卖错了吗？',
      'John Huber 复盘迪士尼时，把继续持有的收益和伯克希尔把钱投到别处的回报作比较。这个问题值得保留。伯克希尔后来的成绩却无法证明卖出当天就有同样好的替代机会。若卖掉安徽凤凰，要把当日可买的替代品、换仓成本和持有现金的收益一起记下。'],
    links: [['John Huber · 2014','https://sabercapitalmgt.com/some-thoughts-on-investment-strategies-and-buffetts-1966-disney-investment/']]
  },
  {
    en: ['How much conviction merits concentration?',
      'The 1966 letter allows up to 40% only in exceptional circumstances with low risk of error or drastic value change. The three GF holding companies can lose value together. Combine their exposure before testing a fall in GF earnings. A historical ceiling gives no target weight today.'],
    zh: ['什么时候才有理由集中投资？',
      '1966 年信里，巴菲特把最高四成的仓位留给判断出错概率很低、内在价值也不易剧变的少数情形。吉林敖东、辽宁成大和中山公用可能同时受广发盈利下滑影响。先合并算损失，历史上限不能当成今天的目标仓位。'],
    links: [['Buffett · 1966','https://warren-buffett-archive.vercel.app/doc/1966-01-20-buffett-partnership-letter']]
  },
  {
    en: ['When should we do nothing?',
      'Jeremy Miller organizes the letters around the rules set with partners. Buffett’s May 1969 letter describes a changed opportunity set and personal priorities. If a thinly traded firm only matches a utility after costs, keep the utility and cash as alternatives. Record rejected ideas too.'],
    zh: ['什么时候可以不买？',
      'Jeremy Miller 围绕巴菲特向合伙人说明的规则整理书信。1969 年 5 月的信谈到机会变化，也谈到个人选择。若一家冷门公司的费后回报只够追平公用事业，却更难退出，就把公用事业和现金都留作备选。放弃的理由也要记下来。'],
    links: [['Jeremy Miller · 2016','https://profilebooks.com/work/warren-buffetts-ground-rules/'],['Buffett · 1969','https://www.pragcap.com/wp-content/uploads/2015/07/1969.05.29.pdf']]
  }
];
