import {groupEvidence} from './galaxy-model.mjs';
import {historyRows} from './sector-history.mjs';

// Public citations only. Names identify the groups or brands used in the filings.
export const sectors = [
  {id:'battery',zh:'动力电池',en:'EV batteries',rows:[
    {"code":"300568","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-29/1223371887.PDF","sha":"37a2d911148e1f27e457063d787a7cc30f710394be99c21fa8e58adc8dab69da","received":"2026-12-25T08:42:04+00:00","page":36,"zh":"星源材质","en":"Senior","customers":[["宁德时代","CATL"],["比亚迪","BYD"],["中创新航","CALB"],["国轩高科","Gotion"],["欣旺达","Sunwoda"],["亿纬锂能","EVE Energy"],["韩国LG化学","LG Chem"],["三星SDI","Samsung SDI"]]},
    {"code":"002850","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-18/1223126375.PDF","sha":"032126d0c431e029b3844d322847296d1fe78cbf32f2520600a18cf3ea89ad53","received":"2026-12-25T08:54:06+00:00","page":13,"zh":"科达利","en":"Kedali","customers":[["宁德时代","CATL"],["中创新航","CALB"],["松下","Panasonic"],["特斯拉","Tesla"],["亿纬锂能","EVE Energy"],["欣旺达","Sunwoda"],["蜂巢能源","SVOLT"],["广汽集团","GAC"]]}
  ]},
  {id:'auto',zh:'汽车零部件',en:'Auto parts',rows:[
    {"code":"002920","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-03-15/1222806371.PDF","sha":"5c90ac0020a33d7e8c7d50c52964abfd983b4d12bd94bc3a6f83e2faa58ffcaa","received":"2026-12-25T16:21:48+00:00","page":16,"zh":"德赛西威","en":"Desay SV","customers":[["理想汽车","Li Auto"],["奇瑞汽车","Chery"],["吉利汽车","Geely"],["长城汽车","Great Wall"],["小鹏汽车","XPeng"],["比亚迪","BYD"],["广汽丰田","GAC Toyota"],["长安福特","Changan Ford"]]},
    {"code":"603596","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-23/1223218080.PDF","sha":"a3ac5d89cb1d91438289777660f2c0cc1f2e02c8c1208efb539d537aa6ccd248","received":"2026-12-25T15:59:55+00:00","page":14,"zh":"伯特利","en":"Bethel","customers":[["通用汽车","GM"],["福特汽车","Ford"],["沃尔沃","Volvo"],["东风日产","Dongfeng Nissan"],["北京现代","Beijing Hyundai"],["广汽丰田","GAC Toyota"],["长安福特","Changan Ford"],["长安马自达","Changan Mazda"]]}
  ]},
  {id:'medicine',zh:'医药研发服务',en:'Drug R&D',rows:[
    {"code":"688202","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-22/1223196033.PDF","sha":"d7ccf2c351f034bdf78cfb6a784d2e9e83a6b6efa3e85fd38dd2e698cdf85849","received":"2026-12-25T08:40:39+00:00","page":53,"zh":"美迪西","en":"Medicilon","customers":[["恒瑞医药","Hengrui"],["扬子江药业","Yangtze River"],["上海医药","Shanghai Pharma"],["丽珠医药","Livzon"],["华润医药","CR Pharma"],["石药集团","CSPC"],["华东医药","Huadong"],["人福医药","Humanwell"],["齐鲁制药","Qilu"],["复星医药","Fosun Pharma"]]}
  ]},
  {id:'medical',zh:'医疗设备',en:'Medical devices',rows:[
    {"code":"300760","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-29/1223371173.PDF","sha":"4bb8bfaa68fbbe2c9a07198a32e3228ecfcf067e1ddd42fa44fa52fdca63622b","received":"2026-12-25T16:51:44+00:00","page":38,"zh":"迈瑞医疗","en":"Mindray","customers":[["皇家北岸医院","Royal North Shore"],["格里菲斯基地医院","Griffith Base"],["菲律宾国家心脏中心","Philippine Heart"],["武里南医院","Buriram Hospital"],["约翰亨特医院","John Hunter"]]}
  ]},
  {id:'packaging',zh:'食品饮料包装',en:'Beverage packaging',rows:[
    {"code":"002752","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-29/1223365749.PDF","sha":"a641957d288aed4a56169969cfb5ae4ab47c56f34226ddc636956e80d39d3a0c","received":"2026-12-26T00:41:47+00:00","page":13,"zh":"昇兴股份","en":"Shengxing","customers":[["养元饮品","Yangyuan"],["广药王老吉","Wanglaoji"],["银鹭集团","Yinlu"],["承德露露","Chengde Lulu"],["青岛啤酒","Tsingtao"],["华润雪花","CR Snow"],["燕京啤酒","Yanjing"],["达利集团","Dali"],["嘉士伯","Carlsberg"]]}
  ]},
  {id:'food',zh:'食品零售',en:'Food retail',rows:[
    {"code":"603345","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-29/1223385636.PDF","sha":"91e063371871c8f84c6481b7ea54a144e108c0c337cbcc776947dfc55a7a30d7","received":"2026-12-25T15:49:10+00:00","page":14,"zh":"安井食品","en":"Anjoy","customers":[["大润发","RT-Mart"],["永辉","Yonghui"],["沃尔玛","Walmart"],["物美","Wumart"],["天虹","Rainbow"]]}
  ]},
  {id:'machinery',zh:'工程机械',en:'Construction machinery',rows:[
    {"code":"601100","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-29/1223384610.PDF","sha":"a3f59f923d7085790496d534cadc91565d58c0f665fec7b54146cbe42240bde6","received":"2026-12-25T16:51:41+00:00","page":11,"zh":"恒立液压","en":"Hengli","customers":[["卡特彼勒","Caterpillar"],["日立建机","Hitachi CM"],["久保田建机","Kubota"],["三一","Sany"],["徐工","XCMG"],["柳工","LiuGong"],["铁建重工","CRCHI"]]}
  ]},
  {id:'energy',zh:'能源与密封设备',en:'Energy & seals',rows:[
    {"code":"300470","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-15/1223092159.PDF","sha":"5e499bab487bf79ebdf7fba57c8d2b3b0636a4adb7cf270c8f504586b830a088","received":"2026-12-26T00:28:09+00:00","page":19,"zh":"中密控股","en":"Sinoseal","customers":[["中石化","Sinopec"],["中石油","Zhongshiyou"],["中海油","CNOOC"],["国家管网","PipeChina"],["国家能源集团","CHN Energy"],["延长石油","Yanchang"],["中广核集团","CGN"],["中核集团","CNNC"]]}
  ]},
  {id:'wafer',zh:'硅片设备',en:'Wafer equipment',rows:[
    {"code":"300316","year":2024,"url":"https://static.cninfo.com.cn/finalpage/2025-04-19/1223152654.PDF","sha":"4573e65cd42391ee340b8298d80547ae6755fd901ed5f94c948c7c4e25ddfef6","received":"2026-12-25T16:05:45+00:00","page":14,"zh":"晶盛机电","en":"Jingsheng","customers":[["中环领先","Zhonghuan LX"],["上海新昇","Shanghai Xinsheng"],["奕斯伟","ESWIN"],["有研硅","Youyan Silicon"],["合晶科技","Wafer Works"],["金瑞泓","Jinruihong"]]}
  ]}
];

const hospitals=new Map([
  ['英国皇家伦敦医院','Royal London'],['日内瓦大学医院','Geneva University'],
  ['比利时鲁汶大学医院','UZ Leuven'],['意大利帕多瓦大学附属医院','Padua University'],
  ['凯恩斯医院','Cairns Hospital'],['赫尔辛基城市医院','Helsinki City'],
  ['新加坡中央医院','Singapore General'],['韩国首尔国立大学医院','Seoul National']
]);

// Place shared customers between the two issuers. Layout carries no financial meaning.
export function network(sector) {
  const issuers=sector.rows;
  const reports=issuers.flatMap(issuer=>{
    const labels=new Map([...issuer.customers,...hospitals]);
    return [issuer,...historyRows.filter(r=>r.code===issuer.code).map(r=>({
      ...r,customers:r.names.map(name=>[name,labels.get(name)])
    }))];
  }).sort((a,b)=>a.year-b.year);
  const buyers=new Map();
  const nodes=issuers.map(({code:id,zh,en},i)=>({
    id,zh,en,group:0,x:issuers.length===1?0:(i?132:-132),y:0,z:0
  }));
  const evidence=[];
  for (const report of reports) {
    for (const [zh,en] of report.customers) {
      const id=sector.id+'-'+zh;
      if (!buyers.has(id)) buyers.set(id,{id,zh,en,group:1,owners:[]});
      const owners=buyers.get(id).owners;
      if (!owners.includes(report.code)) owners.push(report.code);
      evidence.push({from:report.code,to:id,report});
    }
  }
  const count=buyers.size;
  const ordered=[...buyers.values()].sort((a,b)=>b.owners.length-a.owners.length);
  const sides=issuers.map(r=>ordered.filter(n=>n.owners.length===1 && n.owners[0]===r.code));
  const shared=ordered.filter(n=>n.owners.length>1);
  for (const node of ordered) {
    if (issuers.length===1) {
      const angle=2*Math.PI*ordered.indexOf(node)/count;
      Object.assign(node,{x:246*Math.cos(angle),y:205*Math.sin(angle),z:46*Math.cos(2*angle)});
    } else if (node.owners.length>1) {
      Object.assign(node,{x:0,y:180*(2*shared.indexOf(node)/(shared.length-1||1)-1),z:0});
    } else {
      const side=sides[0].includes(node)?0:1;
      const angle=2.85*(sides[side].indexOf(node)/(sides[side].length-1||1)-0.5);
      Object.assign(node,{x:(side?1:-1)*(137+145*Math.cos(angle)),y:207*Math.sin(angle),z:32*Math.sin(angle*2)});
    }
    nodes.push(node);
  }
  return {nodes,reports,active:year=>groupEvidence(evidence,year)};
}
