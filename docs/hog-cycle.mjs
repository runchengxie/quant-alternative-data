import {repo} from './library.mjs';

const copy={
  en:{series:'INDUSTRY STUDIES   /   METHODS ONLY',title:'Through the hog cycle',
    lead:'When hog prices rise, can a Shuanghui shareholder reduce risk by holding a breeder too? First separate what happens to the business from what happens to a portfolio.',
    business:'01   Can a thinner margin still bring in more money?',
    cost:'Compare the change in gross margin with growth in profit attributable to shareholders. Check product prices, sales volumes and frozen stock write-downs before attributing either change to hog prices.',
    example:'Illustration only. At 100 in sales and 80 in cost, gross profit is 20. At 150 and 126, gross profit rises to 24 while the margin falls from 20% to 16%. Net profit still depends on other costs.',
    hedge:'02   Replace some shares with Muyuan or cash?',
    explain:'Try the same allocation in both portfolios. If the breeder falls less than the processor but still loses money, cash would have protected more capital that month. A single month cannot establish long-run protection.',
    demo:'Simulated inputs · not historical results',processor:'Processor return (%)',breeder:'Breeder return (%)',weight:'Share replaced',
    labels:['Processor only','With breeder','With cash'],rank:'A high hog price does not tell us whether the shares are cheap. Rank prices using past months only and compare subsequent one- and three-year holding returns separately.',
    event:'03   What could an investor earn after a forecast?',window:'For Muyuan, Wens and Haid, compare each share with its usual response to the CSI 300 over 20 sessions on either side of the forecast. That price reaction is different from a trade.',
    notice:'Notice date: the time of release is unknown.',buy:'First trading day strictly after the date: assume a purchase at the open.',sell:'Following session: assume a sale at the close. Count the overnight move once.',
    entry:'Buy at open',exit:'Sell at next close',fee:'Round-trip cost (%)',net:'Return after assumed costs',invalid:'Enter valid values in all fields.',
    caveat:'The quoted open and close may not be executable. Excluding incomplete windows uses later information. Earlier exploratory figures with incomplete histories and a double-counted exit day have been withdrawn.',method:'Sources and replay',code:'Calculation code'},
  zh:{series:'行业研究　/　方法演示',title:'穿越猪周期',
    lead:'猪价上涨时，持有双汇的股东加一点养殖股，能少亏钱吗？先把公司的经营变化和股东的投资回报分开看。',
    business:'01　毛利率下降，还能多赚钱吗？',cost:'把毛利率同比变化和归母净利润增速分开，再核对产品售价、销量和冻品减值。仅凭综合毛利率，很难判断猪价究竟让公司少赚了多少钱。',
    example:'假设收入 100 元、成本 80 元，毛利为 20 元。收入涨到 150 元、成本涨到 126 元，毛利率从 20% 降到 16%，毛利却增至 24 元。净利润还要看其他费用。',
    hedge:'02　减持一部分双汇，买牧原还是留现金？',explain:'试着换掉相同比例的仓位。如果养殖股跌得比加工企业少，但也在跌，那个月留现金就能少亏一些。一个月的结果不能证明长期有效。',
    demo:'模拟输入，非历史回测',processor:'加工企业月收益（%）',breeder:'养殖企业月收益（%）',weight:'替换仓位',labels:['只持加工股','换成养殖股','换成现金'],
    rank:'猪价高，不代表股票便宜。用当时之前的猪价排出高低，再分别比较持股一年和三年的回报。',
    event:'03　看到业绩预告后，能赚到多少？',window:'对牧原、温氏和海大，观察公告前后各 20 个交易日，股价相对沪深 300 的平常表现偏离了多少。要知道实际能不能赚到，还得另算买卖价格。',
    notice:'公告日：只知道日期，未核实具体发布时刻。',buy:'公告日期之后的首个交易日：假设按开盘价买入。',sell:'再下一个交易日：假设收盘卖出。隔夜涨跌只算一次。',
    entry:'买入日开盘价',exit:'下一交易日收盘价',fee:'往返成本（%）',net:'扣除假设成本后的收益',invalid:'请检查各项输入范围。',
    caveat:'开盘价和收盘价未必能实际成交。排除不完整窗口也用到了事后信息。早期探索误用了历史不足的样本，并重复计算卖出日部分收益，相关结论已撤回。',method:'数据出处和复算方法',code:'计算代码'}
};

const el=id=>document.getElementById(id);
const pct=x=>(x>0?'+':'')+x.toFixed(2)+'%';
function numbers(...ids){
  return ids.map(id=>el(id).validity.valid?el(id).valueAsNumber:NaN);
}
function render(){
  const lang=location.hash==='#zh'?'zh':'en', t=copy[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title=t.title+' · Quantamental Research';
  renderAppearance(lang);
  el('switch').textContent=lang==='en'?'中文':'English';
  el('switch').onclick=()=>{location.hash=lang==='en'?'zh':'en'};
  document.querySelectorAll('[data-copy]').forEach(node=>node.textContent=t[node.dataset.copy]);
  el('methods').href=repo+'/blob/main/docs/hog-cycle'+(lang==='zh'?'.zh-CN':'')+'.md';
  el('source').href=repo+'/blob/main/src/quant_alternative_data/evaluation/hog_cycle.py';
  function update(){
    const [sh,my,w]=numbers('sh','my','w'), cash=sh*(1-w/100);
    const returns=[sh,cash+my*w/100,cash];
    el('weight').textContent=w+'%';
    const scale=Math.max(1,...returns.map(Math.abs));
    el('bars').replaceChildren(...returns.map((v,i)=>{
      const row=document.createElement('div'), track=document.createElement('span');
      const bar=document.createElement('i'), value=document.createElement('b');
      row.className='row';track.className='track';
      bar.style.width=Math.abs(v)*50/scale+'%';bar.style.left=(50+Math.min(v,0)*50/scale)+'%';
      track.append(bar);value.textContent=pct(v);row.append(t.labels[i],track,value);return row;
    }));
    if(!returns.every(Number.isFinite)) el('bars').textContent=t.invalid;
    const [buy,sell,fee]=numbers('entry','exit','fee');
    const net=(sell/buy-1)*100-fee;
    el('net').textContent=Number.isFinite(net)?t.net+'  '+pct(net):t.invalid;
  }
  document.querySelectorAll('fieldset input').forEach(input=>input.oninput=update);
  update();
}
window.addEventListener('hashchange',render);
render();
