import {industries, mapLink, topic, repo} from './library.mjs';
import {constellation} from './orbit.mjs';

const messages={
  en:{
    title:'Annual report research',edition:'Alternative data research', line1:'Annual reports,',line2:'connected.',
    introduction:'Can cash flow predict next year’s profits? Which suppliers name TSMC? Explore ten years of financial data and follow the links back to the filings.',
    study:'Explore the research',network:'Open the network',
    previous:'Previous industry',next:'Next industry',
    help:'Drag to rotate · Select for sources',reports:'reports',relationships:'links',
    figures:['Fiscal years screened','Distinct PDFs in the first batch','Industries mapped','Links across 51 reports'],
    selected:'Research highlights',directory:'Browse all topics ↓',library:'Research library',
    picks:{
      cash:['China · FY2016–25','Do cash flows help predict profits?', 'Cash flow slightly improves next-year profit forecasts after adjusting for industry and other factors.','9 comparable years'],
      vintage:['United States · SEC','Which earnings were public?', 'The FY2020 revision screen lost every pair. Original 10-K filings recover 114 on the same issuer list.','185 matched issuers'],
      rd:['China · R&D','Does past R&D predict sales growth?', 'Three years of spending add little to this forecast. Only five years have enough history to test.','5 comparable years'],
      cases:['Semiconductors','Who supplies whom?', 'Trace both directions of a transaction. SmartSens, for example, buys from TSMC.','9 case notes']
    },
    groups:['Company research','Markets & evidence','Methods & project'],
    sector:'Browse by industry',notice:'The network shows selected disclosures. A missing name does not establish customer loss. Independent review is pending.',
    disclaimer:'Research in progress · Updated 26 Dec 2026 UTC. Historical reconstructions do not establish tradable returns.',
    top:'Back to top ↑',search:'Search the library'
  },
  zh:{
    title:'财报研究',edition:'另类数据研究',line1:'从年报读懂',line2:'产业与盈利',
    introduction:'现金流能预示次年盈利吗？哪些公司给台积电供货？查看十年财务数据，沿着供应关系找到年报原文。',
    study:'查看十年研究', network:'打开产业图谱', previous:'上一个行业',next:'下一个行业',
    help:'拖动旋转，点公司名查原文',reports:'份年报',relationships:'条关系',
    figures:['个财年（2016–2025）','首批去重年报（份）','行业主题','条披露关系（51 份年报）'],
    selected:'精选研究',directory:'浏览全部主题 ↓',library:'研究目录',
    picks:{
      cash:['A 股 · 2016–2025 财年','现金流能改善盈利预测吗？','考虑行业等差异后，现金流能小幅改善对次年盈利排名的预测。','9 个可比年度'],
      vintage:['美股 · SEC 年报','当时能看到哪一版财报？','2020 财年，限制快照修订日期后没有一家公司能配齐两年数据。回查原始申报后，可配对 114 家。','185 家公司对照'],
      rd:['A 股 · 研发投入','三年研发投入能预示收入增长吗？','三年研发费用对预测的额外帮助很小。受连续披露限制，只有五个年度可以比较。','5 个可比年度'],
      cases:['半导体 · 供应关系','谁在给谁供货？','沿着年报查清供货方向。比如思特威向台积电采购，这条关系要从买方披露查起。','9 组案例']
    },
    groups:['公司研究','市场与数据','方法与项目'],
    sector:'按行业浏览',notice:'图谱呈现年报披露的部分关系，尚待独立复查。未列名不能证明客户流失。',
    disclaimer:'研究进行中 · 2026 年 12 月 26 日 UTC 更新。历史复算不能证明当时可交易或能获得相应收益。',
    top:'返回顶部 ↑',search:'搜索研究目录'
  }
};
const $=id=>document.getElementById(id);
const groups=[
  ['cash','rd','exits','pilot','changes','network','cases'],
  ['coverage','vintage','international','earnings','markets','universe','evidence'],
  ['methods','exitMethods','vintageMethods','parse','original','filings','protocol','market','more','reuse','java','setup','backlog']
];
const show=constellation($('globe'));
let lang,t;
let index=Math.max(0,industries.findIndex(s=>s.id===new URLSearchParams(location.search).get('sector')));
function element(tag,text) {
  const node=document.createElement(tag);
  if (text!==undefined) node.textContent=text;
  return node;
}
function link(key, label) {
  const item=topic(key,lang);
  const a=element('a',label??item.name);
  a.href=item.href;
  return a;
}
function preview() {
  const s=industries[index], count=s.view.active(0).length, name=$('networkName');
  name.textContent=s[lang]+' ↗';
  name.href=$('go-map').href=mapLink(s.id,lang);
  $('helpText').textContent=s.view.reports.length+' '+t.reports+' · '+count+' '+t.relationships+' · '+t.help;
  show(s,lang);
}
function turn(n) {
  index=(index+n+industries.length)%industries.length;
  preview();
}
function render() {
  lang=location.hash==='#zh'?'zh':'en';
  t=messages[lang];
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';
  document.title='Filing Atlas · '+t.title;
  renderAppearance(lang);
  $('switch').textContent=lang==='zh'?'English':'中文';
  $('switch').onclick=()=>{location.hash=lang==='zh'?'en':'zh'};
  for(const k of ['edition','line1','line2','introduction','selected','disclaimer','top']) $(k).textContent=t[k];
  $('go-study').textContent=t.study;
  $('go-study').href=topic('cash',lang).href;
  $('go-map').textContent=t.network;
  $('prev').setAttribute('aria-label',t.previous);
  $('next').setAttribute('aria-label',t.next);
  preview();
  const count=industries.reduce((n,s)=>n+s.view.active(0).length,0);
  $('numbers').replaceChildren(...['cash','coverage','network','evidence'].map((k,i)=>{
    const a=link(k,'');
    a.append(element('b',[10,10000,industries.length,count][i].toLocaleString(lang)),element('span',t.figures[i]));
    return a;
  }));
  $('directory-link').textContent=t.directory;
  $('directory-link').href='index.html?view=library#'+lang;
  $('picks').replaceChildren(...Object.entries(t.picks).map(([key,[scope,question,text,size]])=>{
    const a=link(key,'');
    a.append(element('span',scope),element('h3',question),element('p',text),element('small',size));
    return a;
  }));
  $('library-title').textContent=t.library;
  $('finder').textContent=t.search;
  $('browse').replaceChildren(...groups.map((group,i)=>{
    const column=element('div');
    column.append(element('h3',t.groups[i]));
    for (const key of group) {
      const a=link(key);
      a.append(element('span',topic(key,lang).external?'↗':'→'));
      column.append(a);
    }
    return column;
  }));
  const sectors=element('div');
  for(const s of industries) {
    const a=element('a',s[lang]);
    a.href=mapLink(s.id,lang);
    sectors.append(a);
  }
  $('industry-list').replaceChildren(element('h3',t.sector),sectors,element('p',t.notice));
  $('todo').href=topic('backlog',lang).href;
  $('todo').textContent=topic('backlog',lang).name+' ↗';
  $('repo').href=repo;
  $('top').href=topic('overview',lang).href;
}
$('prev').onclick=()=>turn(-1);
$('next').onclick=()=>turn(1);
$('networkName').setAttribute('aria-live','polite');
$('finder').onclick=()=>$('atlas-query').click();
window.addEventListener('hashchange',render);
render();
if(new URLSearchParams(location.search).get('view')==='library') {
  $('directory').focus({preventScroll:true});
  $('directory').scrollIntoView();
}
