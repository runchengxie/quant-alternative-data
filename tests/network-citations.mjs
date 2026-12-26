// Stream the public page references for the offline Java audit. No file or network access.
import {industries} from '../docs/library.mjs';
import {contextOnly,printedName} from '../docs/network-notes.mjs';

// Selected literal names, not automatic company matches. Keep variants scoped to one source.
const literal = {
  '600481:2020':['AP','台积电'],
  '600481:2021':['台积电','长期协议'],
  '600481:2023':['换热器','空分']
};

function labels(sector,r) {
  if (sector.id==='chips') {
    const names=new Map(sector.view.nodes.map(n=>[n.id,n.zh]));
    return (r.customers || r.suppliers).map(id=>printedName(r,names.get(id)));
  }
  return r.customers.map(([name])=>printedName(r,name));
}

function record(r,kind,terms) {
  if(!terms?.length || terms.some(t=>!t||/[|"\r\n,]/.test(t)) || new Set(terms).size!==terms.length)
    throw Error('Invalid labels for '+r.code+' '+r.year);
  const parts=[r.code,r.year,r.url,r.sha,r.page,kind,terms.join('|')];
  if(parts.some(v=>!v||/[,"\r\n]/.test(v))) throw Error('Invalid citation');
  return parts.join(',');
}

const rows=industries.flatMap(s=>s.view.reports.map(r=>record(r,'links',labels(s,r))));
for(const r of contextOnly) rows.push(record(r,'context',literal[r.code+':'+r.year]));
console.log(['code,year,url,sha256,page,kind,labels',...rows.sort()].join('\n'));
