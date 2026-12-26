// Pages reviewed for context only. Never turn these rows into edges.
export const contextOnly = [
  {"code":"600481","year":2020,"url":"https://static.cninfo.com.cn/finalpage/2021-04-10/1209669392.PDF","sha":"6bd8da3f9de96e6a54592dddff6439cd265add0e8947d6cae503b60601baef03","received":"2026-12-25T23:18:03+00:00","page":11},
  {"code":"600481","year":2021,"url":"https://static.cninfo.com.cn/finalpage/2022-03-08/1212521667.PDF","sha":"d0a15711c9b9beafa6adfb57fba82a3657a03298aed44ebe93cfc8944f08cb23","received":"2026-12-25T21:37:17+00:00","page":10},
  {"code":"600481","year":2023,"url":"https://static.cninfo.com.cn/finalpage/2024-04-26/1219839886.PDF","sha":"dbd29bb1a6c17e3490021bc22a5965427fd3c0ec2a88a8e238fafdf43b912169","received":"2026-12-25T08:46:54+00:00","page":14}
];

// Aliases are specific to the issuer, fiscal year and name on the verified page.
// These labels match brands or groups. They do not identify a contractual legal entity.
export function printedName(report,name) {
  if (report.code==='688126' && name==='联华电子') return report.year===2020?'台联电':'联电';
  if (report.code==='002850' && report.year<=2024 && name==='宁德时代') return 'CATL';
  if (name==='SK 海力士') return '海力士';
  return name;
}

// Each note cites the issuer's own report, including years that supply context only.
export const notes={
  chips:{
    code:'600481', years:[2020,2021,2022,2023,2024],
    zh:['项目里出现台积电，谁签的约？',
      '双良节能在 2020 年报里写明，台积电项目的签约方是 AP。次年披露的是项目交付和长期协议。2022 年公司明确写到为 AP 供应汽化器。2023 年所选页没有这条记录。到 2024 年，公司写明持续向台积电供货。图中保留两条有明确供货表述的记录，无法从中判断台积电首次采购的日期。'],
    en:['Whose name was on the agreement?',
      'Shuangliang named AP as the counterparty on a TSMC project in 2020. The 2021 report describes project delivery and supply agreements. In 2022 the company identified itself as a vaporizer supplier to AP. The selected 2023 page does not name that link. In 2024 Shuangliang described ongoing supply to TSMC. Only the two explicit supply statements appear on the map. Neither dates the first purchase.']
  },
  battery:{
    code:'002850',years:[2020,2021,2022,2023,2024,2025],
    zh:['广汽集团何时出现？',
      '只读 2022 年以后的选例，科达利在 2024 年报里才列出广汽集团。往前翻两年，2020 和 2021 年报里已经有这个名字。2022 和 2023 年的选例未列名，无法据此判断合作中断。'],
    en:['When did GAC first appear?',
      'Starting in 2022 would make GAC look new to Kedali’s customer list in 2024. The 2020 and 2021 reports already name the group. Its absence from our 2022 and 2023 selections cannot establish a break in business.']
  },
  auto:{
    code:'002920',years:[2020,2024,2025],
    zh:['长安福特有两家披露方',
      '德赛西威的六份年报都列有长安福特。伯特利在 2020 至 2024 年的五份年报中也列出了它。2025 年我们只有德赛西威的样本，图中少了一条线，伯特利当年的客户情况仍待核对。'],
    en:['Two suppliers name Changan Ford',
      'Desay SV names Changan Ford in all six reports. Bethel also lists it from 2020 to 2024. We only have the Desay SV sample for 2025, leaving the Bethel relationship unresolved that year.']
  },
  medicine:{
    code:'688202',years:[2020,2022,2024],
    zh:['中间缺了一年','美迪西在 2020 年和 2022 至 2024 年的选例都列出恒瑞医药。缺少 2021 年样本，因此只能确认这四年有记录，无法认定连续五年披露。'],
    en:['A year in the middle is missing','Medicilon names Hengrui in 2020 and again in 2022 through 2024. That gives us four observations. Without the 2021 sample we cannot count five consecutive disclosures.']
  },
  medical:{
    code:'300760',years:[2020,2021,2024],
    zh:['每年举例的医院不同','迈瑞医疗在 2020 年提到英国皇家伦敦医院，2021 年举例时出现了比利时鲁汶大学医院。每年只选了几家机构，无法从示例数量推算医院客户总数。'],
    en:['Hospitals as examples','Mindray named the Royal London Hospital in 2020 and UZ Leuven in 2021. These are selected examples. Counting their names cannot tell us how many hospitals use the company’s equipment.']
  },
  packaging:{
    code:'002752',years:[2021,2023,2025],
    zh:['五次列名，一条关系','昇兴股份连续五年在选例里列出青岛啤酒。合看年份时，两家公司之间只画一条线。要判断销售变化，还需要每年对应的销售额。'],
    en:['Five mentions, one link','Shengxing names Tsingtao Brewery in all five annual selections. The overview draws one link. Determining how sales changed would require the annual amounts.']
  },
  food:{
    code:'603345',years:[2021,2022,2023],
    zh:['商超名单里再次出现的天虹','安井食品的 2021 年报列出天虹，2022 年选例未列，2023 年又出现。图谱记录名单的变化，无法判断它在 2022 年有没有销售。'],
    en:['Rainbow returns to the list','Anjoy names Rainbow in 2021 and 2023. The 2022 selection lacks the name. The list alone leaves that year’s sales to Rainbow unknown.']
  },
  machinery:{
    code:'601100',years:[2020,2022,2024],
    zh:['名单相同，金额仍待查','恒立液压连续五年的选例都列出卡特彼勒、三一和徐工等七家客户。名单相同依然可能伴随订单规模变化。'],
    en:['Same names, unknown amounts','The seven customers selected from Hengli’s reports include Caterpillar, Sany and XCMG in all five years. The size of their orders may still have changed.']
  },
  energy:{
    code:'300470',years:[2021,2023,2025],
    zh:['集团名称能说明多少？','中密控股从 2021 至 2025 年都列出了中石化等客户。集团名称可能涵盖多家下属企业，具体合同的买方仍要另查。'],
    en:['A group can have many buyers','Sinopec appears in all five Sinoseal selections from 2021 to 2025. A group name may cover several subsidiaries. Identifying a contracting buyer would require further evidence.']
  },
  wafer:{
    code:'300316',years:[2020,2021,2024],
    zh:['合晶科技连续五年列名','晶盛机电在五份选例中都列出合晶科技。2020 年的图只画出这一个客户，因为我们沿用 2024 年选例回查。早期年报原文还列出了其他企业。'],
    en:['Five years of Wafer Works','Wafer Works appears in five Jingsheng selections. Only one link appears in 2020 because we traced names from the 2024 selection. The original 2020 report lists other companies too.']
  }
};
