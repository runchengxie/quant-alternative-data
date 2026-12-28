// Transcribed from the paired public pages, in integer fen. Both columns
// describe the same period. null marks a blank cell in the published table.
export const comparisons=[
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
