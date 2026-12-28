import {counts} from './statement-counts.mjs';
import {copy} from './reading-copy.mjs';

// Manually read from the linked consolidated statements. Keep fen as integers.
// The airline prints whole millions. Its signs and original unit are retained.
export const reports = [
  {code:'600875', en:'Dongfang Electric', zh:'东方电气', page:94, date:'2025-04-30', id:'1223414665',
    scale:0, measure:'difference', entries:[6969513572347,6859273574135,110209861261,30136951]},
  {code:'002673', en:'Western Securities', zh:'西部证券', page:141, date:'2025-04-24', id:'1223244113',
    scale:0, measure:'difference', entries:[671204709134,366863439060]},
  {code:'600115', en:'China Eastern Airlines', zh:'中国东航', page:123, date:'2025-03-29', id:'1222948804',
    scale:6, measure:'expense', entries:[13212000000000,-34300000000]},
  {code:'600816', en:'J-Yuan Trust', zh:'建元信托', page:72, date:'2025-02-28', id:'1222663037',
    scale:0, year:2024, measure:'line', entries:[31033374181,468468468,3251487742,27313417971],
    prior:{year:2023, page:77, date:'2024-04-25', id:'1219800752',
      entries:[33423413092,null,2906585183,30516827909]}},
  {code:'000090', en:'Tagen Group', zh:'天健集团', page:91, notePage:177, date:'2025-04-22', id:'1223189112',
    scale:0, measure:'difference', entries:[2209685747311,2095661952826,114023794485]}
];
export const articleLink=(code,lang,year)=>'reading.html?code='+code+(year?'&year='+year:'')+'#'+lang;
export const sourceLink=doc=>'https://static.cninfo.com.cn/finalpage/'+doc.date+'/'+doc.id+'.PDF#page='+doc.page;
export function example(code,year) {
  const report=reports.find(r=>r.code===code)||reports[0];
  return report.prior&&String(report.prior.year)===String(year) ? {...report,...report.prior} : report;
}

export function difference(report) {
  const [a,b]=report.entries;
  return report.measure==='difference' ? a-b : b;
}

export function money(fen,scale,lang) {
  if(fen===null) return copy[lang].blank;
  const digits=scale===6?0:2;
  const fmt=new Intl.NumberFormat(lang==='zh'?'zh-CN':'en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
  const unsigned=fmt.format(Math.abs(fen)/10**(scale+2));
  return fen<0?'('+unsigned+')':unsigned;
}

const {revenue:r,parts}=counts;
export const groups=[
  ['java',r.java],['manual',r.visual],['parts',parts.confirmed],
  ['total',r.total_java+r.total_visual-parts.confirmed],['other',r.no_heading+r.different_date]
];
export const sample=groups.reduce((n,[,v])=>n+v,0);
export const same=r.java+r.visual+parts.confirmed;
export const beforeTable=['net_profit','rd_expenses','total_assets','total_liabilities','ocf_net'].map(key=>{
  const {java,visual,opposite,unavailable}=counts.fields[key];
  return [key,java,visual,opposite,unavailable,counts.statements-java-visual-opposite-unavailable];
});
export const table=beforeTable.map(([key,java,visual,opposite,unavailable,open])=>{
  const {same}=counts.followUp.fields[key];
  return [key,java,visual+same,opposite,unavailable,open-same];
});
export const followUp={documents:counts.followUp.documents,total:0,same:0,scope:0,caption:0};
for(const {same,scope,caption} of Object.values(counts.followUp.fields)) {
  followUp.total+=same+scope+caption;
  followUp.same+=same;
  followUp.scope+=scope;
  followUp.caption+=caption;
}
