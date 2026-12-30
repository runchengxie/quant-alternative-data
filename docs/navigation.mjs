import {annotate} from './annotations.mjs';
import {topic, findTopics} from './library.mjs';

const labels = {
  en:{contents:'On this page',print:'Print / Save PDF',compact:['Home','Research','Study','Map','Data','Index'],section:'Annual report research', title:'Main navigation', skip:'Skip to content', search:'Search',
    hint:'Company, ticker, industry or topic', empty:'No matches. Try a company name or a shorter phrase.',
    close:'Close', library:'All topics', pages:'Pages', papers:'Notes', more:'Related pages',
    menu:'Navigation menu', popular:'Quick links', results:'Matches'},
  zh:{contents:'本页目录',print:'打印或保存 PDF',compact:['首页','投资','十年','图谱','数据','目录'],section:'财报与产业研究', title:'主导航', skip:'跳到正文',  search:'搜索', hint:'搜索公司、股票代码、行业或主题',
    empty:'没有找到结果，试试公司简称或更短的关键词。',close:'关闭', library:'全部主题',
    pages:'互动页面', papers:'研究文档',more:'相关页面',menu:'导航菜单',popular:'常用入口',results:'匹配结果'}
};
const bar=document.querySelector('header'), controls=bar.querySelector('.controls');
const main=document.querySelector('main'), related=main.querySelector('.pages');
const icon=(paths)=>'<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">'+paths+'</svg>';
const skip=document.createElement('a');
main.id='content';
main.tabIndex=-1;
skip.className='atlas-skip';
skip.href='#content';
skip.onclick=e=>{e.preventDefault();main.focus()};
document.body.prepend(skip, bar);
bar.className='atlas-nav';
bar.innerHTML=`
<div class="atlas-row">
  <div class="issue"><span id="atlas-section"></span><time datetime="2026-12-30" id="atlas-date"></time></div>
  <a class="brand" href="index.html">Filing <i>Atlas</i></a>
  <nav id="atlas-sections"></nav>
  <div class="atlas-actions">
    <button id="atlas-query" type="button" aria-haspopup="dialog" aria-keyshortcuts="Control+k Meta+k /">
      ${icon('<circle cx="10" cy="10" r="7"/><path d="m15.5 15.5 6 6"/>')}<span></span><kbd>/</kbd>
    </button>
    <button id="atlas-menu" type="button" aria-expanded="false" aria-controls="atlas-sections">
      ${icon('<path d="M3 6h18M3 12h18M3 18h18"/>')}
    </button>
  </div>
</div>`;
if (related) main.append(related);
const get=id=>document.getElementById('atlas-'+id);
const nav=get('sections'), trigger=get('query'), menu=get('menu');
menu.before(controls);
const dialog=document.createElement('dialog');
dialog.className='atlas-search';
dialog.setAttribute('aria-labelledby','atlas-caption');
dialog.innerHTML=`
  <form method="dialog">
    <label for="atlas-input" id="atlas-caption"></label>
    <button type="submit" id="atlas-close">${icon('<path d="M5 5l14 14M19 5 5 19"/>')}</button>
  </form>
  <input type="search" autocomplete="off" spellcheck="false" id="atlas-input" aria-controls="atlas-results">
  <div role="status" id="atlas-count"></div>
  <div id="atlas-results"></div>`;
document.body.append(dialog);
const input=get('input'), results=get('results');
let lang,t;
function toggle(open) {
  bar.classList.toggle('is-open',open);
  menu.setAttribute('aria-expanded',String(open));
}
function draw() {
  lang=location.hash==='#zh'?'zh':'en';
  t=labels[lang];
  skip.textContent=t.skip;
  get('section').textContent=t.section;
  const issueDate=get('date');
  issueDate.textContent=new Intl.DateTimeFormat(lang==='zh'?'zh-CN':'en-GB',
    {dateStyle:'long',timeZone:'UTC'}).format(new Date(issueDate.dateTime))+' UTC';
  bar.querySelector('.brand').href=topic('overview',lang).href;
  nav.setAttribute('aria-label',t.title);
  const home=location.pathname.endsWith('/');
  const sectionLabel=(a,full,i)=>{
    const compact=document.createElement('span'),label=document.createElement('span');
    label.textContent=full;
    compact.textContent=t.compact[i];
    compact.className='short';
    a.append(label,compact);
  };
  const directoryView=(home || location.pathname.endsWith('/index.html')) && new URLSearchParams(location.search).get('view')==='library';
  nav.replaceChildren(...['overview','investing','cash','network','coverage'].map((key,i)=>{
    const a=document.createElement('a'), page=topic(key,lang);
    a.href=page.href;
    if(key==='coverage'&&['/jp-ledger.html','/jp-reviews.html','/rd-screen.html'].some(path=>location.pathname.endsWith(path)))a.setAttribute('aria-current','true');
    if(key==='investing'&&['/profit-spreads.html','/profit-pairs.html','/rd-selection.html','/profit-ranks.html','/inventory.html','/inventory-mix.html','/business-mix.html','/gross-profit.html','/kr-cash.html','/spending.html','/sales.html','/cash.html','/cash-forecast.html'].some(p=>location.pathname.endsWith(p)))a.setAttribute('aria-current','true');
    sectionLabel(a,page.name,i);
    if ((new URL(a.href).pathname===location.pathname || home && key==='overview') && !directoryView) a.setAttribute('aria-current','page');
    return a;
  }));
  const all=document.createElement('a');
  all.href='index.html?view=library#'+lang;
  sectionLabel(all,t.library,5);
  if (directoryView) {
    all.setAttribute('aria-current','page');
    all.onclick=e=>{
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      document.getElementById('directory').scrollIntoView();
    };
  }
  nav.append(all);
  annotate(lang);
  editionTools();
  related?.setAttribute('aria-label',t.more);
  menu.setAttribute('aria-label',t.menu);
  trigger.setAttribute('aria-label',t.search);
  trigger.querySelector('span').textContent=t.search;
  input.placeholder=t.hint;
  get('caption').textContent=t.hint;
  get('close').setAttribute('aria-label',t.close);
  if (dialog.open) search();
  toggle(false);
}
function search() {
  const rows=findTopics(input.value,lang);
  get('count').textContent=!input.value.trim()?t.popular:rows.length?t.results+' · '+rows.length:t.empty;
  results.replaceChildren(...rows.map(row=>{
    const a=document.createElement('a'), detail=document.createElement('span');
    a.href=row.href;
    detail.textContent=row.group || (row.external ? t.papers+' ↗' : t.pages);
    a.append(row.name,detail);
    a.onclick=()=>dialog.close();
    return a;
  }));
  results.scrollTop=0;
}
function openSearch() {
  toggle(false);
  input.value='';
  search();
  dialog.showModal();
  input.focus();
}
input.oninput=search;
dialog.onkeydown=e=>{
  if(e.isComposing) return;
  if (e.key==='Enter'&&e.target===input) { e.preventDefault();results.firstElementChild?.click();return; }
  if(!['ArrowUp','ArrowDown'].includes(e.key) || e.target===get('close')) return;
  e.preventDefault();
  if (e.target===input) (e.key==='ArrowDown'?results.firstElementChild:results.lastElementChild)?.focus();
  else ((e.key==='ArrowDown'?e.target.nextElementSibling:e.target.previousElementSibling)||input).focus();
};
dialog.onclick=e=>{
  const b=dialog.getBoundingClientRect();
  if (e.target===dialog && (e.clientX<b.left || e.clientX>b.right || e.clientY<b.top || e.clientY>b.bottom)) dialog.close();
};
document.addEventListener('keydown',e=>{
  if (e.defaultPrevented || e.isComposing || dialog.open) return;
  if(e.key==='Escape' && bar.classList.contains('is-open')) {toggle(false);menu.focus();return}
  if(e.target.closest('input,textarea,select,[contenteditable]')) return;
  if ((e.key==='/' && !e.altKey && !e.ctrlKey && !e.metaKey) || (e.key.toLowerCase()==='k' && (e.ctrlKey||e.metaKey))) {
    e.preventDefault();
    openSearch();
  }
});
menu.onclick=e=>{
  const opening=!bar.classList.contains('is-open');
  toggle(opening);
  if (opening && !e.detail) nav.firstElementChild.focus();
};
document.addEventListener('click',e=>{ if (!bar.contains(e.target) || nav.contains(e.target)) toggle(false) });
bar.addEventListener('focusout',e=>{if (e.relatedTarget && !bar.contains(e.relatedTarget)) toggle(false)});
trigger.onclick=openSearch;
window.addEventListener('hashchange',draw);
draw();

// Fragments select the language. Move focus without replacing the fragment.
function editionTools(){
  const anchor=main.querySelector('.article-opening') || (main.querySelector('#scrub') && main.querySelector('h1')?.closest('.line'));
  if(!anchor)return;
  const tools=main.querySelector('.edition-tools') || document.createElement('div');
  tools.className='edition-tools';
  const index=document.createElement('details'), title=document.createElement('summary');
  const list=document.createElement('ol'), print=document.createElement('button');
  title.textContent=t.contents;
  index.append(title,list);
  index.ontoggle=()=>{
    if(!index.open)return;
    const headings=Array.from(main.querySelectorAll('h2[id]')).filter(h=>h.getClientRects().length && h.innerText.trim());
    list.replaceChildren(...headings.map(h=>{
      const li=document.createElement('li'), jump=document.createElement('button');
      jump.type='button';
      jump.textContent=h.innerText.trim();
      jump.onclick=()=>{
        index.open=false;
        h.tabIndex=-1;
        h.focus({preventScroll:true});
        h.scrollIntoView({block:'start'});
      };
      li.append(jump);
      return li;
    }));
  };
  print.type='button';
  print.textContent=t.print;
  print.onclick=()=>window.print();
  tools.replaceChildren(index,print);
  if(!tools.isConnected)anchor.after(tools);
  const figures=main.querySelectorAll('h2:is(#cohort,#relationship,#chart,#verification,#plotTitle,#causes,#later)');
  figures.forEach((h,i)=>{h.dataset.figure=(lang==='zh'?'图 ':'Fig. ')+String(i+1).padStart(2,'0')});
}
