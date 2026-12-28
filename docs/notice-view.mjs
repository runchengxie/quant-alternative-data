import {lookup, matches, noticeLink, oldCode} from './notice-model.mjs';

const labels={
  en:{
    find:'Name, code or year',type:'Document type',all:'All types',
    placeholder:'Try 400205',previous:'Previous five',next:'Next five',
    none:'No matching documents. Try the original six-digit code or select all types.',
    forms:{exchange:'Share exchange',election:'Cash election',registration:'Registration',
      transfer_notice:'Transfer schedule',board_record:'Later record'},
    delisted:'Delisted per register',source:'Main source',more:'Related record',date:'Source date',
    board:'Transfer board code',start:'Announced start',other:'Date in registration notice',
    swap:'New shares per old share',cash:'Optional cash per share',
    exchange:'A shareholder could receive shares in another company. Eligibility, fractional shares and delivery still need verification.',
    election:'The cash price applied to valid elections. The payment notice gives a total across investors, so we cannot infer what one shareholder received.',
    registration:'The notice describes how to register the shares after delisting. A board code alone says nothing about when a particular holder could sell.',
    transfer_notice:'The document gives a scheduled start. It does not tell us whether a shareholder placed an order or found a buyer.',
    board_record:'A later record identifies the same company under a new code. It cannot tell us when the shares first became transferable.',
    calendar:'Later disclosure',
    schedules:{
      '400097':'The original exit was June 1, 2021. Transfers could start 90 days later, with auctions on Mondays, Wednesdays and Fridays. This gives no price at the original exit.',
      '400099':'The schedule states December 8, 190 days after June 1, 2021. A later report lists board entry on December 18. The company reported trading on December 17. The later date cannot identify the first trade.',
      '400172':'The initial schedule allowed three auctions a week. A subsequent notice changed the frequency to once per week from September 4, 2023. Check later changes before assuming any order could trade.',
      '400191':'The initial notice scheduled an auction every weekday. The trading calendar, eligibility and available volume on June 3, 2024 still need checking.'
    },
    disputed:'The two documents differ by a day. Both dates precede the June 2020 observation. We kept the original date and flagged the discrepancy.',
    delayed:'The corrected notice put the first transfer 18 days after June 1, 2020. A later quote would answer a different question.',
    separation:'Documents may appear after the event. Dates follow China Standard Time (UTC+8).',
    back:'Back to the list ↑',
    pages:(a,b,n)=>a+'–'+b+' of '+n
  },
  zh:{
    find:'公司、代码或退市年份',type:'文件类别',all:'全部类别',
    placeholder:'试试 400205',previous:'上五家',next:'下五家',
    none:'没有匹配的公告。试试六位原代码，或改为全部类别。',
    forms:{exchange:'换股',election:'现金选择权',registration:'股份确权',
      transfer_notice:'转让日公告',board_record:'后续文件'},
    delisted:'证券主表退市日',source:'查看原文',more:'对照文件',date:'所引文件日期',
    board:'退市板块代码',start:'公告所列开始转让日',other:'确权公告所列退市日',
    swap:'每股可换新股',cash:'每股现金选择价',
    exchange:'股东可按换股比例取得另一家公司的股份。还得核对持有资格、零碎股怎么处理，以及新股何时到账。',
    election:'股东要在规定期限内有效申报，才能按这个价格拿到现金。汇付公告给的是合计数，无法推算某个股东实际拿了多少钱。',
    registration:'公告说明怎样把股票登记到退市板块。拿到代码后，持有人何时能卖、是否有人愿意接手，还需要其他记录。',
    transfer_notice:'公告列出了开始转让的日期。仅凭公告无法判断股东有没有下单，能否找到买家。',
    board_record:'后续文件能把原公司和新代码对上。仅凭这份文件，无法判断股份从哪天起可以转让。',
    calendar:'后续公告',
    schedules:{
      '400097':'原定观察日是 2021 年 6 月 1 日。公告列出的开始转让日晚了 90 天，初期每周一、三、五集合竞价。原定日期仍然缺价。',
      '400099':'转让公告写明 12 月 8 日开始，比 2021 年 6 月 1 日晚 190 天。后来的报告把进入板块时间列为 12 月 18 日，但公司已披露 12 月 17 日有交易，不能把 18 日当作首次成交日。',
      '400172':'初期每周集合竞价三次。后续公告明确从 2023 年 9 月 4 日起改为每周一次。判断以后能否成交，还要逐期查转让安排。',
      '400191':'公告安排周一至周五每天集合竞价一次。2024 年 6 月 3 日能否卖出，还需核对当时的交易日历、持股资格和成交量。'
    },
    disputed:'两份公告的退市日期差了一天，都早于 2020 年 6 月的观察日。研究沿用证券主表日期，保留分歧。',
    delayed:'更正公告把开始转让日列在 2020 年 6 月 19 日，比原定观察日 6 月 1 日晚了 18 天。后来的报价不能填回当天。',
    separation:'文件可能在事后发布。日期均为北京时间（UTC+8）。',
    back:'返回名录 ↑',
    pages:(a,b,n)=>'第 '+a+'–'+b+' 家，共 '+n+' 家'
  }
};

const $=id=>document.getElementById(id);
const initial=new URLSearchParams(location.search).get('notice');
let selected=lookup(initial) || (initial ? null : lookup('600747'));
let first=true;

function el(tag,content) {
  const node=document.createElement(tag);
  node.textContent=content;
  return node;
}

function read(r,lang,t) {
  const doc=$('document');
  if(!r) {
    doc.replaceChildren(el('p',t.none));
    return;
  }
  const fmt=new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',{dateStyle:'long',timeZone:'Asia/Shanghai'});
  const date=s=>fmt.format(new Date(s.slice(0,4)+'-'+s.slice(4,6)+'-'+s.slice(6)+'T12:00:00+08:00'));
  const head=el('h3',r.issuer);
  head.lang='zh-Hans';
  head.append(el('span',r.symbol));
  const ledger=el('dl','');
  const add=(name,value)=>ledger.append(el('dt',name),el('dd',value));
  add(t.delisted,date(r.delisted));
  if(r.alternate_delisted) add(t.other,date(r.alternate_delisted));
  if(r.board_code) add(t.board,r.board_code);
  if(r.announced_start) add(t.start,date(r.announced_start));
  if(r.successor) add(t.swap,r.shares_per_old+' · '+r.successor);
  if(r.cash_option_cny) add(t.cash,'CNY '+r.cash_option_cny);
  add(t.date,date(r.source_date));
  const note=t.schedules[r.board_code]??(r.alternate_delisted ? t.disputed : r.symbol==='600747.SH' ? t.delayed : t[r.form]);
  const later={
    '400099':'https://www.neeq.com.cn/disclosure/2021/2021-12-22/1640160938_287499.pdf#page=1',
    '400172':'https://www.neeq.com.cn/disclosure/2023/2023-08-31/1693470769_511418.pdf#page=1'
  };
  const refs=el('div','');
  refs.className='references';
  for(const [src,label] of [[r.source,t.source],[r.context,t.more],[later[r.board_code],t.calendar]]) {
    if(!src) continue;
    const link=el('a',label+' ↗');
    link.href=src;
    link.target='_blank';
    link.rel='noopener noreferrer';
    refs.append(link);
  }
  const back=el('button',t.back);
  back.className='return';
  back.onclick=()=>showList();
  doc.replaceChildren(el('b',t.forms[r.form]),head,ledger,el('p',note),refs,el('small',t.separation),back);
}

function showList() {
  $('directory').scrollIntoView();
  $('filter').focus({preventScroll:true});
}
const compact=()=>matchMedia('(max-width:780px)').matches;
function showDocument() {
  $('document').focus({preventScroll:true});
  $('document').scrollIntoView({block:'start'});
}

export function directory(lang) {
  const t=labels[lang], filter=$('filter'), kind=$('kind'), list=$('issuers');
  const last=kind.value;
  kind.replaceChildren(new Option(t.all,''),...Object.entries(t.forms)
    .filter(([key])=>matches('',key).length).map(([k,v])=>new Option(v,k)));
  kind.value=last;
  $('lookup-label').textContent=t.find;
  $('type-label').textContent=t.type;
  filter.placeholder=t.placeholder;
  if(first && initial && !selected) filter.value=initial;
  $('back').setAttribute('aria-label',t.previous);
  $('forward').setAttribute('aria-label',t.next);
  $('jump').onclick=e=>{
    if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey) return;
    e.preventDefault();
    showList();
  };
  const size=5;
  function draw(changed) {
    const collection=matches(filter.value,kind.value);
    if(!collection.includes(selected)) selected=collection[0];
    const start=selected?Math.floor(collection.indexOf(selected)/size)*size:0;
    const slice=collection.slice(start,start+size);
    const choose=(r,open=false)=>{
      selected=r;
      draw(true);
      if(open && compact()) showDocument();
      else list.querySelector('[aria-current]')?.focus({preventScroll:true});
    };
    list.replaceChildren(...slice.map(r=>{
      const b=el('button','');
      const name=el('span',r.issuer);
      name.lang='zh-Hans';
      b.append(el('span',oldCode(r)),name,el('span',r.delisted.slice(0,4)));
      b.setAttribute('aria-controls','document');
      if(r===selected) b.setAttribute('aria-current','true');
      b.onclick=()=>choose(r,true);
      return b;
    }));
    $('back').disabled=start===0;
    $('forward').disabled=start+size>=collection.length;
    $('back').onclick=()=>choose(collection[start-size]);
    $('forward').onclick=()=>choose(collection[start+size]);
    $('range').textContent=slice.length?t.pages(start+1,start+slice.length,collection.length):'0';
    read(selected,lang,t);
    $('jump').href=noticeLink(selected || lookup('600747'),lang);
    if(changed) {
      const url=new URL(location.href);
      if(selected) url.searchParams.set('notice',oldCode(selected));
      else url.searchParams.delete('notice');
      history.replaceState(null,'',url);
    }
  }
  filter.oninput=kind.onchange=()=>{selected=null;draw(true)};
  filter.onkeydown=e=>{
    if(e.key==='Enter' && selected) showDocument();
  };
  draw(false);
  if(first && initial) {
    if(compact() && selected) showDocument();
    else $('directory').scrollIntoView();
  }
  first=false;
}
