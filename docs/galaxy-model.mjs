export {contextOnly} from './network-notes.mjs';
// Coordinates are editorial. Each issuer's annual disclosure supports only the named year.
export const nodes = [
  ['300666','KFMI','江丰电子',0,-140,-123,47],
  ['688126','NSIG','沪硅产业',0,-224,40,20],
  ['688082','ACM Shanghai','盛美上海',1,144,-117,-27],
  ['600481','Shuangliang','双良节能',1,-40,30,-50],
  ['688213','SmartSens','思特威',3,115,147,44],
  ['ap','AP','AP',4,-145,6,58],
  ['tsmc','TSMC','台积电',2,-106,128,36],
  ['umc','UMC','联华电子',2,-286,-79,-40],
  ['smic','SMIC','中芯国际',2,20,-58,42],
  ['sk','SK hynix','SK 海力士',2,-9,-202,-30],
  ['hh','HHGrace','华虹宏力',2,-265,-192,36],
  ['gf','GlobalFoundries','格罗方德',2,-275,147,-40],
  ['stm','STMicro','意法半导体',2,-199,215,12],
  ['samsung','Samsung Elec.','三星电子',2,8,224,23],
  ['ymtc','YMTC','长江存储',2,117,-216,24],
  ['cx','Hefei Changxin','合肥长鑫',2,253,-186,-30],
  ['huahong','Hua Hong Group','华虹集团',2,287,-90,-32],
  ['tf','Tongfu','通富微电',3,260,-12,32],
  ['jhic','Hefei Nexchip','合肥晶合',2,113,39,-25],
  ['wlcsp','WLCSP','晶方科技',3,256,77,17],
  ['ht','Huatian','华天科技',3,260,173,-45],
  ['ky','Keyang','科阳半导体',3,146,238,-46]
].map(([id,en,zh,group,x,y,z])=>({id,en,zh,group,x,y,z}));

export const reports = [
  {"code":"300666","year":2020,"url":"https://static.cninfo.com.cn/finalpage/2021-04-16/1209708950.PDF","sha":"c38696f691a0dd157e29b01e96d64b8f8490f71b31b85bab9b9c74f80714b9da","received":"2026-12-25T22:23:27+00:00","page":37,"customers":["tsmc","umc","smic","sk","hh"]},
  {"code":"300666","year":2021,"url":"https://static.cninfo.com.cn/finalpage/2022-04-26/1213119071.PDF","sha":"a14d267076aa0f684b48e92ac3f069b09e47e8e331cadd7e48c1d56997f41ff8","received":"2026-12-25T20:41:36+00:00","page":44,"customers":["tsmc","umc","smic","sk","hh"]},
  {"code":"600481","year":2022,"url":"https://static.cninfo.com.cn/finalpage/2023-04-25/1216560014.PDF","sha":"6aa714cd7d2959bce77a3a7cf129ad4e7f56ac940ceb8373da9e2968c81e99ca","received":"2026-12-25T19:52:59+00:00","page":14,"customers":["ap"]},
  {"code":"688082","year":2021,"url":"https://static.cninfo.com.cn/finalpage/2022-03-02/1212482273.PDF","sha":"373cfb0027038822e185382149d2c5d09bbfec696619de3fd3b56aed89213cd5","received":"2026-12-25T21:43:10+00:00","page":13,"customers":["ymtc","smic","sk","huahong","tf"]},
  {"code":"688126","year":2020,"url":"https://static.cninfo.com.cn/finalpage/2021-04-28/1209845103.PDF","sha":"7b0c86762aecd179642d650f331cbda091bb5692c8461111faf32c05ba428b88","received":"2026-12-25T23:00:52+00:00","page":12,"customers":["tsmc","umc","smic","hh","gf","stm"]},
  {"code":"688126","year":2021,"url":"https://static.cninfo.com.cn/finalpage/2022-04-13/1212897753.PDF","sha":"8742bfdf816114b7f1863475cd5280607b9b6221a0f916f68d5b6e62d273900e","received":"2026-12-25T21:20:43+00:00","page":14,"customers":["tsmc","umc","smic","hh","gf","stm"]},
  {"code":"300666","year":2022,"page":36,"url":"https://static.cninfo.com.cn/finalpage/2023-04-07/1216346771.PDF","sha":"9dc288fbacbd76afe0d62e78a42f0c14d43949c1c0da4a316b247c3b918ee099","received":"2026-12-25T18:54:36Z","customers":["tsmc","umc","smic","sk","hh"]},
  {"code":"300666","year":2023,"page":40,"url":"https://static.cninfo.com.cn/finalpage/2024-04-25/1219801041.PDF","sha":"d43bc998b7f3f5e18af3f968f2a9254104a559ddb5c56ae6541ccdf4fa93680c","received":"2026-12-25T08:55:34Z","customers":["tsmc","umc","smic","sk","hh"]},
  {"code":"300666","year":2024,"page":36,"url":"https://static.cninfo.com.cn/finalpage/2025-04-16/1223102295.PDF","sha":"36c140d6c1a0402569d7c7b17bca8dd600c4abf6bef8247fa474391f09cc21ad","received":"2026-12-25T08:55:36Z","customers":["tsmc","umc","smic","sk","hh"]},
  {"code":"300666","year":2025,"page":22,"url":"https://static.cninfo.com.cn/finalpage/2026-04-16/1225108970.PDF","sha":"c5108e68fba47734e5275e82e21664e36cff35fbed126f77044cb53938f00597","firstSeen":"2026-12-24T15:28:54.816021Z","customers":["tsmc"]},
  {"code":"600481","year":2024,"page":14,"url":"https://static.cninfo.com.cn/finalpage/2025-04-30/1223420153.PDF","sha":"4977850b1f6867e0856e24f5786e1fb8ca0c849a322c92073822fba2f2a75b33","received":"2026-12-25T08:46:56Z","customers":["tsmc"]},
  {"code":"688082","year":2022,"page":5,"url":"https://static.cninfo.com.cn/finalpage/2023-02-25/1215966376.PDF","sha":"24fe76f1965e688505ea871e500e0b585054f4b14cc995f6911f57523fafe1bb","received":"2026-12-25T19:59:03Z","customers":["ymtc","smic","cx","sk","huahong","tf"]},
  {"code":"688082","year":2023,"page":5,"url":"https://static.cninfo.com.cn/finalpage/2024-02-29/1219209620.PDF","sha":"eb608e74d874b4f73a3f5b365a9b9582961bb9c04bf7db7c73b971c988876887","received":"2026-12-25T09:00:48Z","customers":["ymtc","smic","cx","sk","huahong","tf"]},
  {"code":"688082","year":2024,"page":5,"url":"https://static.cninfo.com.cn/finalpage/2025-02-27/1222651596.PDF","sha":"6db89e438ac1c4affd979133df492e66262a74c6034c2b24be8355793823b2c4","received":"2026-12-25T09:00:50Z","customers":["ymtc","smic","cx","sk","huahong","tf"]},
  {"code":"688126","year":2022,"page":14,"url":"https://static.cninfo.com.cn/finalpage/2023-04-11/1216371280.PDF","sha":"95beecbb1f8b0a0a0ad8cedfcac7abf1a8b7c9a187d5c7d1f2b56939b7d8ef3e","received":"2026-12-25T19:35:08Z","customers":["tsmc","umc","smic","hh","gf","stm"]},
  {"code":"688126","year":2023,"page":14,"url":"https://static.cninfo.com.cn/finalpage/2024-04-13/1219596239.PDF","sha":"588cfe793a8ac06bda30baef93851f50e34a1b56f3e7cd08391ee364a57e97e3","received":"2026-12-25T17:57:58Z","customers":["tsmc","umc","smic","hh","gf","stm"]},
  {"code":"688126","year":2024,"page":14,"url":"https://static.cninfo.com.cn/finalpage/2025-04-24/1223237698.PDF","sha":"c46e7ae3fb2596943c090f91c2fcd31e128ddfd53b6934ea4a0ace1933160ee9","received":"2026-12-25T16:31:06Z","customers":["tsmc","umc","smic","hh","gf","stm"]},
  {"code":"688213","year":2022,"page":35,"url":"https://static.cninfo.com.cn/finalpage/2023-04-29/1216711693.PDF","sha":"a1a10e4d4a611caee9791004760ad1a28f035880bf7c74895f96d59ddd1242f0","received":"2026-12-25T19:03:05Z","suppliers":["tsmc","samsung","jhic","wlcsp","ht","ky"]},
  {"code":"688213","year":2023,"page":27,"url":"https://static.cninfo.com.cn/finalpage/2024-04-27/1219885247.PDF","sha":"58c3d7a666c0991b622e391acb6e60c30701c41f323e3018b70953ced44304ab","received":"2026-12-25T08:59:21Z","suppliers":["tsmc","samsung","jhic","wlcsp","ht","ky"]},
  {"code":"688213","year":2024,"page":28,"url":"https://static.cninfo.com.cn/finalpage/2025-04-19/1223155210.PDF","sha":"b7b35cba18f0e0253f5558c777a72e2aa3f85fdb6fd039e204584d0ba2aa937e","received":"2026-12-25T08:59:23Z","suppliers":["tsmc","samsung","jhic","wlcsp","ht","ky"]}
];
export const evidence = reports.flatMap(report=>[
  ...(report.suppliers||[]).map(from=>({from,to:report.code,report})),
  ...(report.customers||[]).map(to=>({from:report.code,to,report}))
]);
export function active(year) { return groupEvidence(evidence,year); }

export function groupEvidence(evidence,year) {
  const pairs=new Map();
  for (const {from,to,report} of evidence) {
    if (year && report.year!==year) continue;
    const key=from+'>'+to;
    if (!pairs.has(key)) pairs.set(key,[from,to,[]]);
    pairs.get(key)[2].push(report);
  }
  return [...pairs.values()];
}
export function adjacent(id,year) {
  return active(year).filter(([a,b])=>a===id||b===id)
    .map(([a,b,sources])=>({id:a===id?b:a,upstream:b===id,sources}));
}
