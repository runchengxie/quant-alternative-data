import {records} from './us-pair-data.mjs';
import {years,combineCounts,format} from './pair-model.mjs';
import {table} from './research-table.mjs';
import {el} from './growth-plot.mjs';
import {topic} from './library.mjs';

const text={
  zh:{
    more:'查美股为什么缺结果 →',title:'美股多等三个月，能补齐几对？',
    time:'配对财年',period:y=>y?y+' 财年配对':'六年合计',
    line:(absent,n,added,extra)=>'5 月底有 '+absent+' 对还不能判胜负，涉及 '+n+' 条缺失的公司年度记录。'+(added==='0'?'等到 8 月底，一条也没补回。':'等到 8 月底，补回 '+added+' 条结果，多判定 '+extra+' 对。'),
    headers:['核对到哪天','查全 / 全部','赢 / 输','反超率','算上缺失'],
    dates:y=>[5,8].map(m=>(y?y+2+' 年 ':'每年 ')+m+' 月 31 日'),
    window:'只延长查次年盈利的时间。原配对、当时能用的财报和已知结果都不变。上方的试算仍以 5 月底为准。六年反超率按年平均。',
    why:n=>'到 5 月底，为什么还差 '+n+' 条？',
    reasons:['未找到原版 10-K','不在核对时限内','原件不唯一','未标 XBRL 格式','多份金额冲突','净利润和总资产都没读到','只缺净利润','只缺总资产','总资产不为正'],
    timing:(n,m,a,b)=>'未找到原报的 '+n+' 条里，'+m+' 条有登记、报送或上市状态通知。再查结账日相差不超过 90 天的年报，找到 '+a+' 条不同结账日的 10-K 或过渡年报线索，'+b+' 条境外发行人年报线索。都不替代原报。',
    forms:'这些公司还交过什么文件？',
    detail:(a,x,b,y)=>'按公司年度统计，缺结果的一组有 '+a+'（'+x+'）出现过终止登记、暂停报送或撤销上市的相关通知。结果齐全的一组为 '+b+'（'+y+'）。',
    limit:'这些通知（表格 15 或 25）可能在配对之后才出现，也可能只涉及某一类证券。不能据此认定普通股退市，也不能把缺失算成亏损。',
    method:'查阅申报条件和缺失原因 ↗'
  },
  en:{
    more:'Trace the missing US results →',title:'US pairs after three more months',
    time:'Year of pairing',period:y=>y?'Paired in FY'+y:'All six years',
    line:(absent,n,added,extra)=>'At the May cutoff, '+absent+' unresolved pairs lacked '+n+' company results. '+(added==='0'?'Waiting through August recovered no further results.':'Waiting through August recovered '+added+' results and settled '+extra+' more pairs.'),
    headers:['Verify through','Known / total','Wins / losses','Win rate','Range'],
    dates:y=>['May 31','August 31'].map(m=>m+(y?', '+(y+2):'')),
    window:'Only the time allowed to check next-year earnings changes. Keep the same peers, starting inputs and known results. The slider above still uses May. Six-year rates give every year equal weight.',
    why:n=>'Why were '+n+' results missing in May?',
    reasons:['No matching 10-K','Outside the window','Several originals','No XBRL flag','Conflicting values','Neither amount found','No net income amount','No asset amount','Nonpositive assets'],
    timing:(n,m,a,b)=>'Of the '+n+' without an original, '+m+' had a registration, reporting or listing notice. Searching year ends within 90 days found '+a+' with a different 10-K date or a transition report and '+b+' with a foreign annual form. We did not substitute these filings.',
    forms:'Who is missing?',
    detail:(a,x,b,y)=>'Registration, reporting or listing notices (Forms 15 and 25) appeared under the same identifier for '+a+' of missing company-years ('+x+') and '+b+' of known company-years ('+y+').',
    limit:'A notice may come after pairing and may concern a different security class. It does not establish a common-stock delisting or a loss.',
    method:'Read the filing rules and gap analysis ↗'
  }
};

export function verifyThrough(year,data=records){
  const selected=year===null?data:data.filter(r=>r.year===year);
  const sum=a=>a.reduce((n,k)=>n+k,0);
  const tally=key=>selected[0][key].map((_,i)=>sum(selected.map(r=>r[key][i])));
  const count=key=>{
    const [total,reg,list,both,,other,foreign]=tally(key);
    const notices=reg+list-both;
    return {total,notices,other,foreign,share:total?100*notices/total:null};
  };
  const scores=key=>combineCounts(selected.map(r=>r[key]));
  return {
    may:scores('may'),august:scores('august'),added:tally('late')[0],
    missing:count('unresolved'),known:count('known'),noReport:count('absent'),
    groups:tally('reasons').slice(1)
  };
}

export function filingEvidence(state,lang,seek,open){
  const $=id=>document.getElementById(id),write=(id,v)=>{$(id).textContent=v};
  const {market,year}=state,t=text[lang],{count,range,rate}=format(lang);
  const active=market==='US';
  $('us-check').hidden=!active;
  $('us-more').hidden=active;
  write('us-more',t.more);
  $('us-more').onclick=open;
  if(!active)return;
  const {may,august,missing,known,noReport,groups,added}=verifyThrough(year);
  const control=$('us-year'),periods=[null,...years];
  control.setAttribute('aria-label',t.time);
  control.replaceChildren(...periods.map(y=>new Option(t.period(y),y??'',false,y===year)));
  control.onchange=()=>seek(periods[control.selectedIndex]);
  write('us-title',t.title);
  write('us-result',t.line(...[may.missing,missing.total,added,august.known-may.known].map(count)));
  table('us-clock',t.headers,[may,august].map((r,i)=>[
    t.dates(year)[i],count(r.known)+' / '+count(r.total),count(r.wins)+' / '+count(r.losses),
    rate(r.rate),range(r.low,r.high)
  ]));
  write('us-window',t.window);
  write('us-why',t.why(count(missing.total)));
  $('us-causes').replaceChildren(...groups.flatMap((n,i)=>{
    if(!n)return [];
    const row=el('div',undefined,'bar'),track=el('i'),bar=el('b');
    track.setAttribute('aria-hidden','true');
    bar.style.width=n*100/missing.total+'%';
    track.append(bar);
    row.append(el('div',t.reasons[i]),track,el('span',count(n)));
    return [row];
  }));
  write('us-periods',t.timing(...[noReport.total,noReport.notices,noReport.other,noReport.foreign].map(count)));
  write('us-forms',t.forms);
  const fraction=r=>count(r.notices)+' / '+count(r.total);
  write('us-notices',t.detail(rate(missing.share),fraction(missing),rate(known.share),fraction(known)));
  write('us-limit',t.limit);
  write('us-method',t.method);
  $('us-method').href=topic('usPairMethods',lang).href;
}
