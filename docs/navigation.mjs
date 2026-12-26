import {topic, findTopics} from './library.mjs';

const labels = {
  en:{title:'Main navigation', skip:'Skip to content', search:'Search',
    hint:'Company, ticker, industry or topic', empty:'No matches. Try a company name or a shorter phrase.',
    close:'Close', library:'All topics', pages:'Pages', papers:'Notes', more:'Related pages',
    menu:'Navigation menu', popular:'Quick links', results:'Matches'},
  zh:{title:'主导航', skip:'跳到正文',  search:'搜索', hint:'搜索公司、股票代码、行业或主题',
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
  <a class="brand" href="index.html">
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
      <circle cx="16" cy="16" r="13"/><ellipse cx="16" cy="16" rx="6" ry="14" transform="rotate(42 16 16)"/>
      <path d="M3 19Q12 26 29 12"/><circle cx="24" cy="6" r="3.6" fill="currentColor" stroke="none"/>
    </svg>Filing Atlas
  </a>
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
  bar.querySelector('.brand').href=topic('overview',lang).href;
  nav.setAttribute('aria-label',t.title);
  const home=location.pathname.endsWith('/');
  const directoryView=(home || location.pathname.endsWith('/index.html')) && new URLSearchParams(location.search).get('view')==='library';
  nav.replaceChildren(...['overview','cash','network','coverage'].map(key=>{
    const a=document.createElement('a'), page=topic(key,lang);
    a.href=page.href;
    a.textContent=page.name;
    if ((new URL(a.href).pathname===location.pathname || home && key==='overview') && !directoryView) a.setAttribute('aria-current','page');
    return a;
  }));
  const all=document.createElement('a');
  all.href='index.html?view=library#'+lang;
  all.textContent=t.library;
  if (directoryView) {
    all.setAttribute('aria-current','page');
    all.onclick=e=>{
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      document.getElementById('directory').scrollIntoView();
    };
  }
  nav.append(all);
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
