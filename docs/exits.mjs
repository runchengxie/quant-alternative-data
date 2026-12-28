import {directory} from './notice-view.mjs';
import {dates,horizons,select} from './exit-model.mjs';
import {topic} from './library.mjs';

const labels={
  en:{
    status:'MAINLAND CHINA   /   12-MONTH FOLLOW-UP   /   COVERAGE',
    title:'Why were prices missing a year later?',
    answer:'We found 176 missing prices for 173 stocks. The reason varies by year. In June 2018, all 51 gaps were trading suspensions. In June 2025, 26 of 37 stocks had already left the exchange.',
    causes:'What happened on the scheduled date?',which:'Exit date',all:'All dates',
    reason:['Trading suspended','Listing suspended','Already delisted'],
    total:'Missing prices',focus:'How to read the records',
    description:'A daily suspension record identifies a halt. A suspension of listing is a separate exchange decision. Delisted securities can carry rights that survive the last listed price.',
    base:'The cash and R&D studies share 29 missing observations. Each security on each date counts once here. The dates are the original 12-month endpoints, not the fiscal years.',
    later:'How soon did a quote return?',
    units:'Select a row. Left shows trading sessions since the scheduled date. Right shows how many gaps had a qualifying quote by then.',
    duration:n=>n===1?'By the next session':'Within '+n+' sessions',
    detail:(n,missing)=>'A qualifying quote returned for '+n+' of these cases. '+missing+' remained without one. We require positive volume, close and adjustment factor on the same code.',
    boundary:'The original window stops at 20 sessions. Longer searches describe coverage only. Follow-up ends at the first valid quote, delisting, 252 sessions or December 2, 2026, whichever comes first. No later prices replace the original observations.',
    listing:'What happens after delisting?',
    jump:'Look up the 61 delistings ↓',
    notice:'Five companies arranged share exchanges. One offered cash to eligible shareholders. We found transfer board codes for the other 55. Six primary documents postdate the scheduled exit. Of six announced starts, three came too late. Search all years below.',
    limits:'A quoted price cannot prove a trade could have filled. We have no verified individual settlement amounts. This is a check of evidence, not a track record.'
  },
  zh:{
    status:'沪深 A 股　/　持有满一年　/　数据核对',
    title:'为什么一年后查不到股价了？',
    answer:'173 只股票在不同日期出现了 176 次缺价。2018 年 6 月的 51 次全有停牌记录。到 2025 年 6 月，37 次里有 26 次是因为股票已经退市。',
    causes:'原定到期日发生了什么？',which:'到期日',all:'全部日期',
    reason:['当日停牌','暂停上市','已经退市'],total:'缺价合计',focus:'三种情况怎么区分？',
    description:'停牌有当日记录。暂停上市要查交易所决定。退市后原股票代码没有报价，股东仍可能持有换来的股份或其他权利。',
    base:'现金和研发研究中有 29 次缺价重叠。这里按证券和日期去重。所选日期指持有满一年的到期日，与财年不同。',
    later:'过了多久，才重新找到报价？',
    units:'点任意一行查看。左侧是到期后经过的交易日数，右侧是截至当时累计找回报价的次数。',
    duration:n=>n===1?'下一个交易日内':n+' 个交易日内',
    detail:(n,missing)=>'其中 '+n+' 次重新查到报价，还有 '+missing+' 次没查到。只认原代码，要求当日成交量、收盘价和复权因子都为正。',
    boundary:'原检查窗口止于 20 个交易日。更长时间只查有无报价。找到报价、股票退市、满 252 个交易日或到 2026 年 12 月 2 日时停止，以最早发生的为准。后来的价格不填回原日期。',
    listing:'退市以后，股份怎么处理？',
    jump:'查 61 家公司的退市公告 ↓',
    notice:'5 家安排了换股，1 家提供现金选择权。其余 55 家都查到了退市板块代码。6 份主要文件晚于原定到期日。查到开始转让日的 6 家中，3 家在到期日之后才开始转让。下方可以查所有年份。',
    limits:'有报价也可能无法按该价格成交。缺少投资者实际交割记录，无法据此确认回收金额。图表只说明数据覆盖情况。'
  }
};
const $=id=>document.getElementById(id);
const params=new URLSearchParams(location.search);
let selected=select(params.get('date'),params.get('sessions')), lang, t;
function el(tag,text) {
  const n=document.createElement(tag);
  if(text!=null) n.textContent=text;
  return n;
}
function mark(i) {
  const n=el('i');
  n.className='c'+i;
  n.setAttribute('aria-hidden','true');
  return n;
}
function choose(day, sessions) {
  selected=select(day,sessions);
  const {total,causes,series,index,n,found}=selected;
  $('when').value=String(selected.day);
  $('mix').replaceChildren();
  $('reasons').replaceChildren();
  causes.forEach((count,i)=>{
    const part=mark(i), name=el('dt',t.reason[i]);
    part.style.width=100*count/total+'%';
    $('mix').append(part);
    name.prepend(mark(i));
    $('reasons').append(name,el('dd',count));
  });
  $('reasons').append(el('dt',t.total),el('dd',total));
  [...$('timeline').children].forEach((button,i)=>{
    button.setAttribute('aria-pressed',String(i===index));
    button.setAttribute('aria-label',t.duration(horizons[i])+' · '+series[i]+' / '+total);
    button.lastElementChild.textContent=series[i];
    button.querySelector('b').style.width=100*series[i]/total+'%';
  });
  $('duration').textContent=t.duration(n);
  $('fraction').textContent=found+' / '+total;
  $('detail').textContent=t.detail(found,total-found);
  const url=new URL(location.href);
  if(selected.day) url.searchParams.set('date',selected.day);
  else url.searchParams.delete('date');
  url.searchParams.set('sessions',n);
  history.replaceState(null,'',url);
}
function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=labels[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Filing Atlas';
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const key of ['status','title','answer','jump','causes','which','focus','description','base','later','units','boundary','listing','notice','limits']) {
    $(key).textContent=t[key];
  }
  const fmt=new Intl.DateTimeFormat(lang,{dateStyle:'medium',timeZone:'Asia/Shanghai'});
  $('when').replaceChildren(new Option(t.all,0),...dates.map(([day])=>{
    const iso=String(day).replace(/(\d{4})(\d{2})(\d{2})/,'$1-$2-$3');
    return new Option(fmt.format(new Date(iso+'T12:00:00+08:00')),day);
  }));
  $('timeline').replaceChildren(...horizons.map(n=>{
    const button=el('button'), bar=el('i');
    bar.append(el('b'));
    button.append(el('span',n),bar,el('strong'));
    button.onclick=()=>choose(selected.day,n);
    return button;
  }));
  for(const [id,key] of [['method','exitMethods'],['study','cash']]){
    const target=topic(key,lang);
    $(id).textContent=target.name+(target.external?' ↗':' →');
    $(id).href=target.href;
  }
  choose(selected.day,selected.n);
  directory(lang);
}
$('when').onchange=e=>choose(e.target.value,selected.n);
window.addEventListener('hashchange',render);
render();
