// Transcribed from the paired public pages, in integer fen. Both columns
// describe the same period. null marks a blank cell in the published table.
export const comparisons=[
  {id:'000789',code:'000789',original:{date:'2025-04-23',id:'1223212912',page:83},
    later:{date:'2026-03-27',id:'1225035202',page:82},index:0,
    steps:[{date:'2026-01-24',id:'1224947426',page:1},{date:'2026-02-12',id:'1224977043',page:2,through:3}],
    rows:[[595657992844,592105807233],[492409822017,488857636406]]},
  {id:'002567',code:'002567',original:{date:'2021-04-02',id:'1209626148',page:122},
    later:{date:'2022-04-29',id:'1213212330',page:143},index:1,
    rows:[[1852685333968,1852685333968],[1851367605652,1852685333968],[1317728316,null]]},
  {id:'002567-9m',code:'002567',original:{date:'2021-10-28',id:'1211401758',page:14},
    later:{date:'2022-10-31',id:'1214963678',page:6},index:1,
    rows:[[1626438137778,1626438137778],[1625533738856,1626438137778],[904398922,null]]},
  {id:'000785',code:'000785',original:{date:'2021-04-29',id:'1209855196',page:168},
    later:{date:'2022-04-22',id:'1213028572',page:197,through:199},index:0,
    rows:[[899290945868,902186207120],[602253326472,604345354717],[3509499933,4312732940]]}
];
export const comparison=id=>comparisons.find(row=>row.id===id);
export const compareLink=({id},lang)=>'reading.html?compare='+id+'#'+lang;
export function change({rows,index}) {
  const [first,later]=rows[index];
  return later-first;
}

// Both columns refer to FY2024. The two intervening notices supply no replacement figures here.
export function timeline(record, at) {
  const sources=[record.original,...record.steps,record.later];
  // Omit the parameter for the full comparison. Invalid dates and dates
  // before the original must never fall forward to the newest column.
  const valid=/^\d{4}-\d{2}-\d{2}$/.test(at)&&Number.isFinite(Date.parse(at))&&
    new Date(at).toISOString().slice(0,10)===at;
  const step=at==null?sources.length-1:valid?sources.findLastIndex(s=>s.date<=at):-1;
  const visible=sources.slice(0,step+1);
  const later=visible.includes(record.later);
  const values=record.rows.map(row=>row.slice(0,later?2:step<0?0:1));
  const gross=values[0].map((sales,i)=>sales-values[1][i]);
  const rates=gross.map((income,i)=>100*income/values[0][i]);
  return {step,sources,visible,later,rows:[...values,gross],rates};
}

export function passes({rows},minimum) {
  // Compare unrounded amounts at an integer threshold in basis points.
  return rows[2].map((gross,i)=>gross*10000>=rows[0][i]*minimum);
}
