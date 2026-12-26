const localeKey='quant-alternative-data.language';
try {
  if (!location.hash && localStorage.getItem(localeKey)==='zh') history.replaceState(null,'','#zh');
} catch {}
const themeKey='quant-alternative-data.theme';
const systemDark=matchMedia('(prefers-color-scheme: dark)');
let appearance='system';
try {
  const saved=localStorage.getItem(themeKey);
  if (saved==='light' || saved==='dark') appearance=saved;
} catch {}
function applyTheme(){
  document.documentElement.dataset.theme=appearance==='system'
    ? (systemDark.matches?'dark':'light') : appearance;
}
applyTheme();
systemDark.addEventListener('change',applyTheme);

const themes={
  en:{label:'Appearance',system:'System',light:'Light',dark:'Dark'},
  zh:{label:'外观',system:'跟随系统',light:'浅色',dark:'深色'}
};
function renderAppearance(language){
  try {localStorage.setItem(localeKey,language)} catch {}
  const menu=document.getElementById('appearance'),copy=themes[language];
  menu.onchange=changeAppearance;
  menu.setAttribute('aria-label',copy.label);
  menu.replaceChildren(...['system','light','dark'].map(key=>new Option(copy[key],key)));
  menu.value=appearance;
  menu.title=copy.label+' · '+copy[appearance];
}
function changeAppearance(event){
  appearance=event.target.value;
  event.target.title=event.target.getAttribute('aria-label')+' · '+event.target.selectedOptions[0].textContent;
  applyTheme();
  try {localStorage.setItem(themeKey,appearance)} catch {}
};
