// Search terms and URL IDs are independent of any prices or accounting data.
export const companies={
  nintendo:['7974','Nintendo','任天堂','Nintendo Switch'],
  capcom:['9697','Capcom','卡普空','卡普康 カプコン'],
  electron:['8035','Tokyo Electron','东京电子','東京エレクトロン TEL'],
  advantest:['6857','Advantest','爱德万测试','愛德萬測試 アドバンテスト'],
  tencent:['00700','Tencent','腾讯控股','腾讯 0700 WeChat'],
  netease:['09999','NetEase','网易','9999'],
  xiaomi:['01810','Xiaomi','小米集团','小米 1810'],
  lenovo:['00992','Lenovo','联想集团','联想 0992']
};
export const manufacturers=['nintendo','electron','advantest','lenovo','xiaomi'];
export function issuerName(id,lang) {
  return companies[id][lang==='zh'?2:1];
}
const reports={
  tencent:['https://www.tencent.com/en-us/investors/financial-reports.html',
    'https://www.tencent.com/zh-cn/investors/financial-reports.html'],
  netease:['https://ir.netease.com/financial-information/annual-reports',
    'https://ir.netease.com/zh-hans/financial-information/annual-reports'],
  xiaomi:['https://ir.mi.com/financial-information/annual-interim-reports',
    'https://ir.mi.com/zh-hans/financial-information/annual-interim-reports'],
  lenovo:['https://investor.lenovo.com/en/publications/reports.php',
    'https://investor.lenovo.com/sc/publications/reports.php']
};

export function reportsLink(id,lang) {
  return reports[id]?.[lang==='zh'?1:0];
}

export function inventoryLink(id,lang,year) {
  const period=year>=2019&&year<=2024?'&year='+year:'';
  return 'inventory.html?company='+id+period+'#'+lang;
}

export function caseLink(id,lang,year,view) {
  return 'spending.html?company='+id+(year?'&year='+year:'')+
    (view==='history'||view==='admin'&&id==='capcom'?'&view='+view:'')+'#'+lang;
}
