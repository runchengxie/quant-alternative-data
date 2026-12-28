export const text={
  en:{
    rubric:'Cash flow   /   Four companies, 2020–25',
    title:'Does less inventory mean more cash?',
    leads:{
      lenovo:'In the year to March 2023, lower inventories and receivables added $6.60 billion to Lenovo’s cash flow. A decline in payables and related balances took out $6.82 billion. Together, the three lines absorbed $228 million.',
      tagen:'Tagen Group reported lower inventories in each of the three years through 2025. Net operating cash fell from CNY 7.10 billion to CNY 167 million over those years. The sharpest offset came from operating payables.',
      nintendo:'In the year to March 2025 Nintendo reported ¥12 billion of operating cash, down from ¥462 billion. Inventory had released cash in the prior year. This time it absorbed ¥334 billion.',
      txn:'Texas Instruments earned $1.71 billion less in 2024, yet operating cash slipped by only $102 million. Inventory still absorbed cash, but the drain was $714 million smaller than a year earlier.'
    },
    companies:'Choose a company',mode:'Measure',modes:['Annual amounts','Change from prior year'],
    play:'Play',pause:'Pause',year:'Year ended',filed:'Filed',at:y=>'Year ended '+y,
    plot:(name,delta)=>name+(delta?' · What changed?':' · From profit to cash'),
    basis:{net:'Net profit',pretax:'Pretax profit'},
    labels:['Inventories','Receivables¹','Payables¹','Other items²','Operating cash'],
    legend:['Total','Addition','Deduction'],sum:'Three lines together',shift:'Change in the three lines',
    units:{CNY:'CNY million',JPY_m:'JPY million',USD_k:'USD million',USD_m:'USD million'},
    printed:{CNY:'CNY',JPY_m:'JPY million',USD_k:'USD thousand',USD_m:'USD million'},
    round:'The steps use unrounded amounts. Labels are rounded.',
    how:'Read down the chart. Each step begins where the previous one ended. The final bar starts at zero.',
    compare:'A positive step adds to the change in operating cash. A smaller cash outflow can also produce a positive step.',
    exact:'Check the amounts in the filing',item:'Line',yearDiff:'Change',
    page:n=>'PDF p. '+n+' ↗', report:n=>'10-K, printed p. '+n+' ↗',
    tax:'Adjustment in the next report, pp. 121–122 ↗',
    scopes:{
      lenovo:'Lenovo includes deposits, prepayments and other receivables on one line. Payables include notes, provisions and accruals. The cash flow statement deducts paid interest and tax from the subtotal in the note.',
      tagen:'Tagen reports operating receivables and payables in aggregate. These cover more than trade credit. We use the consolidated cash reconciliation in the notes, including in 2024 when the statement heading conflicts with its rows.',
      nintendo:'Nintendo lists trade receivables and trade payables. It starts with pretax profit and separately records tax payments and interest and dividends received.',
      txn:'Texas Instruments combines accounts payable and accrued expenses. It reports other operating liabilities separately. The figure comes from the consolidated cash flow statement in each 10-K.'
    },
    notes:{
      lenovo:[
        'Inventory absorbed cash. The reduction in receivables and the increase in payables more than offset it.',
        'The increase in payables exceeded the combined cash tied up in inventory and receivables.',
        'Operating cash rose despite a smaller contribution from the three items. Pretax profit rose by nearly $1 billion.',
        'Look at payables alongside collections. The reduction in payables more than used up the cash released by the other two items.',
        'The direction reversed on all three lines. Their combined effect remained slightly negative.',
        'Pretax profit recovered. Inventory and receivables together absorbed $4.31 billion, more than the $2.56 billion contributed by payables.'
      ],
      tagen:[
        'Operating cash was negative despite positive earnings. The cash tied up in receivables alone exceeded net profit.',
        'Higher operating payables more than offset the combined outflows from inventory and receivables. They may have to be settled later.',
        'The next filing raised 2022 net profit by CNY 2.04 million under a deferred tax rule. A matching reduction in the tax adjustment left cash unchanged. We show the original.',
        'Tagen cited higher property collections and no new land spending. The inventory adjustment alone exceeded CNY 5.85 billion.',
        'The combined adjustment swung from positive to negative. It accounted arithmetically for 92.1% of the year’s drop in operating cash.',
        'Operating payables fell by more than the cash released from inventory. The company also reported roughly CNY 251 million in tax refunds.'
      ],
      nintendo:[
        'Inventory released cash. Higher receivables absorbed an even larger amount.',
        'The company reported a sharp increase in pretax profit. The three items together explained only part of the increase in cash.',
        'Inventory went from releasing cash to absorbing it. The remaining adjustments also became substantially more negative.',
        'Pretax profit fell but operating cash rose. Receivables and payables together offset most of the inventory build.',
        'Inventory released ¥124 billion. The reduction in trade payables absorbed ¥75 billion.',
        'Inventory absorbed cash. Nintendo also cited tax payments. The change in cash cannot be assigned to inventory alone.'
      ],
      txn:[
        'Higher receivables more than offset the positive adjustments from inventory and payables.',
        'Net income and cash both rose. The combined effect of the three lines changed little.',
        'Earnings rose by $980 million. The larger inventory build helps explain why operating cash did not rise with them.',
        'Inventory absorbed $1.24 billion. The cash benefit from lower receivables offset less than a tenth of that amount.',
        'A smaller inventory build accounted for most of the improvement in the three items. Inventory still absorbed cash.',
        'Earnings and cash both recovered. The combined effect of the three items was more negative, so the recovery came from other lines.'
      ]
    },
    residual:'Other items equal operating cash less the first four amounts. This includes the remaining adjustments and any rounding. The residual does not identify a single cause.',
    future:'What happened one year later?',next:(a,b,u)=>'Operating cash changed from '+a+' to '+b+' ('+u+').',
    seeNext:y=>'Explore the '+y+' figures →',noNext:'The series stops in 2025. No later outcome enters this comparison.',
    later:'The next filing became public later. It could not inform the earlier decision.',
    use:'What would make the cash recur?',
    logic:'An inventory reduction can free up cash once. To judge whether it can happen again, check the next production cycle, collection of receivables and when suppliers must be paid. A build ahead of new sales and unsold stock can look alike in this table.',
    limit:'These are four selected companies with different reporting dates and definitions. Compare a company with its own past. The accounting does not establish a stock return.',
    caseLink:'See the 2024 heading conflict →',before:'Company explanation',paper:'Research on predicting cash flow ↗'
  },
  zh:{
    rubric:'经营现金流　/　四家公司，2020 至 2025 年',
    title:'库存少了，现金就多了吗？',
    leads:{
      lenovo:'截至 2023 年 3 月的一年，联想的存货和应收等项目减少，给现金流加了 65.95 亿美元。应付等项目也在减少，又扣去 68.24 亿美元。三项合起来，反倒占用了 2.28 亿美元。',
      tagen:'2023 至 2025 年，天健集团的存货连续三年减少，经营现金流净额却从 70.97 亿元降到 1.67 亿元。抵消存货影响最多的一项，是经营性应付项目。',
      nintendo:'截至 2025 年 3 月的一年，任天堂的经营现金流净额从 4,620.97 亿日元降到 120.69 亿日元。上一年存货减少释放了现金，这一年存货增加，占用了 3,338.37 亿日元。',
      txn:'德州仪器 2024 年净利润少了 17.11 亿美元，经营现金流却只少了 1.02 亿美元。存货依然占用现金，但比上一年少占用了 7.14 亿美元。'
    },
    companies:'选择公司',mode:'查看口径',modes:['当年金额','比上年增减'],
    play:'播放',pause:'暂停',year:'财年截止日',filed:'披露日',at:y=>'截至 '+y,
    plot:(name,delta)=>name+(delta?' · 经营现金流变在哪里？':' · 从利润算到经营现金流'),
    basis:{net:'净利润',pretax:'税前利润'},
    labels:['存货','应收等¹','应付等¹','其他调整²','经营现金流'],
    legend:['合计','加项','减项'],sum:'三项合计',shift:'三项合计比上年增减',
    units:{CNY:'亿元',JPY_m:'亿日元',USD_k:'亿美元',USD_m:'亿美元'},
    printed:{CNY:'元',JPY_m:'百万日元',USD_k:'千美元',USD_m:'百万美元'},
    round:'图上金额经过四舍五入，合计按原数计算。',
    how:'从上往下看，每一步从上一行结束的位置接着算。最后一行从零起画。',
    compare:'正数表示这一项让现金流比上年增加。即使存货还在增加，只要占用的现金比上年少，也会出现正数。',
    exact:'核对原表金额',item:'项目',yearDiff:'增减',
    page:n=>'原报第 '+n+' 页 ↗',report:n=>'10-K 印刷页码 '+n+' ↗',
    tax:'次年年报第 121 至 122 页的调整说明 ↗',
    scopes:{
      lenovo:'联想把贸易应收、应收票据、押金、预付款和其他应收放在一起。应付项包含票据、拨备和应计费用。现金流量表从附注小计中再扣除已付利息和税款，才得到经营现金流净额。',
      tagen:'天健合并列示经营性应收和经营性应付项目，范围比应收和应付账款更宽。2024 年的报表标题与内容有出入，图中使用附注里从合并净利润调到经营现金流的那张表。',
      nintendo:'任天堂列的是销售应收和采购应付。现金流量表从税前利润算起，支付的税款、收到的利息和股息等都要另外调整。',
      txn:'德州仪器把应付账款和应计费用合在一行，另列其他经营性负债。图中金额取自各年 10-K 的合并现金流量表。'
    },
    notes:{
      lenovo:['存货增加占用了现金。应收减少和应付增加带来的正调整更大。','应付等项目增加带来的正调整，超过了存货和应收等项目合计占用的现金。','三项合计的贡献比上一年小，经营现金流仍在增长。这一年税前利润增加了近 10 亿美元。','看回款也要看付款。应付等项目减少，抵消了存货、应收等项目减少带来的全部正调整。','三项的方向都和上年相反，合计仍然小幅占用现金。','税前利润回升。存货和应收等项目合计占用 43.09 亿美元，超过应付等项目增加带来的 25.62 亿美元。'],
      tagen:['公司盈利，经营现金流却为负。单是应收等项目占用的现金，就超过全年净利润。','存货和应收等项目占用现金，应付项目增加抵消了这部分影响。这笔款项日后仍可能要付。','次年年报按递延所得税新规调高了 2022 年净利润约 204 万元，相应调减同额的递延所得税调整项。经营现金流净额没变。图中保留原报数。','公司提到地产项目销售回款增加，当年没有新增土地支出。仅存货减少一项就调增了 58.53 亿元。','三项合计由正转负。按金额计算，合计调整额的变化占全年经营现金流降幅的 92.1%。','经营性应付项目的负调整超过了存货减少带来的正调整。公司还提到，当年收到约 2.51 亿元退税。'],
      nintendo:['存货减少释放了现金，但销售应收增加，占用的现金更多。','税前利润大幅回升。经营现金流的增量中，三项变化只占一小部分。','存货由释放现金转为占用现金。其他调整的负数也明显变大了。','税前利润下降，经营现金流却回升。应收和应付的正调整抵消了大部分存货增加的影响。','存货减少带来 1,238.53 亿日元正调整，采购应付减少又扣去 753.15 亿日元。','存货增加占用了现金。任天堂还提到了缴税的影响，不能把现金流的变化都归给库存。'],
      txn:['应收增加，占用的现金超过存货和应付两项合计带来的正调整。','净利润和经营现金流一起上升，三项合计的影响变化很小。','净利润增加了 9.80 亿美元，存货占用的现金也变多了。经营现金流没有随利润上升。','存货占用了 12.42 亿美元。应收减少带来的正调整还抵不上其中一成。','三项合计有所好转，大部分因为存货占用的现金减少。存货本身仍在增加。','利润和现金流都回升了，三项合计的负数反而变大。回升的原因还得从其他行找。']
    },
    residual:'其他调整等于经营现金流净额减去前四行，包括其余调整和舍入差额。单凭这个差额无法确定具体原因。',
    future:'再过一年，现金流怎么样？',next:(a,b,u)=>'经营现金流净额从 '+a+' 变为 '+b+'（'+u+'）。',
    seeNext:y=>'查看 '+y+' 年的分项 →',noNext:'研究截至 2025 年，没有使用更晚的经营结果。',
    later:'次年年报到后来才披露。当时做判断，无法知道这个结果。',
    use:'这笔现金，明年还能有吗？',
    logic:'存货减少可以释放一笔现金。明年能否再来一次，要看下一轮备货、客户回款和供应商到期货款。为新产品提前备货和旧货积压，在这张表里可能呈现出相同的数字。',
    limit:'这四家公司由研究者选取，结账日和科目范围不同，适合逐家和往年比较。这里的计算无法证明股票有超额收益。',
    caseLink:'看 2024 年原报的表头疑问 →',before:'公司说明',paper:'现金流预测研究原文 ↗'
  }
};
