import {el} from './growth-plot.mjs';

// Reuse column labels when a row stacks on a phone.
export function table(id,labels,rows) {
  const top=el('thead'),head=el('tr'),body=el('tbody');
  for (const text of labels)head.append(Object.assign(el('th',text),{scope:'col'}));
  top.append(head);
  for(const row of rows){
    const tr=el('tr');
    tr.append(Object.assign(el('th',row[0]),{scope:'row'}));
    row.slice(1).forEach((v,i)=>{
      const cell=el('td',v);
      cell.dataset.label=labels[i+1];
      tr.append(cell);
    });
    body.append(tr);
  }
  document.getElementById(id).replaceChildren(top,body);
}
