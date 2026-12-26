import {counts} from './statement-counts.mjs';

// Manually read from the linked consolidated statements. Keep fen as integers.
// The airline prints whole millions. Its signs and original unit are retained.
export const reports = [
  {code:'600875', en:'Dongfang Electric', zh:'东方电气', page:94, date:'2025-04-30', id:'1223414665',
    scale:0, measure:'difference', entries:[6969513572347,6859273574135,110209861261,30136951]},
  {code:'002673', en:'Western Securities', zh:'西部证券', page:141, date:'2025-04-24', id:'1223244113',
    scale:0, measure:'difference', entries:[671204709134,366863439060]},
  {code:'600115', en:'China Eastern Airlines', zh:'中国东航', page:123, date:'2025-03-29', id:'1222948804',
    scale:6, measure:'expense', entries:[13212000000000,-34300000000]}
];
export const articleLink=(code,lang)=>'reading.html?code='+code+'#'+lang;
export const sourceLink=doc=>'https://static.cninfo.com.cn/finalpage/'+doc.date+'/'+doc.id+'.PDF#page='+doc.page;
export const example=code=>reports.find(r=>r.code===code)||reports[0];

export function difference(report) {
  const [a,b]=report.entries;
  return report.measure==='expense' ? b : a-b;
}

export function money(fen,scale,lang) {
  const digits=scale===6?0:2;
  const fmt=new Intl.NumberFormat(lang==='zh'?'zh-CN':'en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
  const unsigned=fmt.format(Math.abs(fen)/10**(scale+2));
  return fen<0?'('+unsigned+')':unsigned;
}

const r=counts.revenue;
export const groups=[
  ['java',r.java],['manual',r.visual],['total',r.total_java+r.total_visual],['other',r.no_heading+r.different_date]
];
export const sample=groups.reduce((n,[,v])=>n+v,0);
export const same=r.java+r.visual;
export const table=['net_profit','rd_expenses','total_assets','total_liabilities','ocf_net'].map(key=>{
  const {java,visual,opposite,unavailable}=counts.fields[key];
  return [key,java,visual,opposite,unavailable,counts.statements-java-visual-opposite-unavailable];
});
