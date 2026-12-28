// Physical PDF pages. A visual observation does not replace a failed automated match.
export const pairs=[
  {"code":"002407","year":2020,"zh":"多氟多","en":"Do-Fluoride","status":"candidate","sides":[{"date":"2020-04-24","id":"1207583496.PDF","start":13,"stop":32,"kind":"operations"},{"date":"2021-04-26","id":"1209788941.PDF","start":15,"stop":39,"kind":"operations"}]},
  {"code":"601600","year":2020,"zh":"中国铝业","en":"Chalco","status":"candidate","sides":[{"date":"2020-03-27","id":"1207408932.PDF","start":17,"stop":40,"kind":"operations"},{"date":"2021-03-24","id":"1209437289.PDF","start":17,"stop":40,"kind":"operations"}]},
  {"code":"601567","year":2020,"zh":"三星医疗","en":"Ningbo Sanxing Medical","status":"candidate","sides":[{"date":"2020-04-30","id":"1207691598.PDF","start":15,"stop":32,"kind":"operations"},{"date":"2021-04-20","id":"1209722383.PDF","start":18,"stop":35,"kind":"operations"}]},
  {"code":"601998","year":2021,"zh":"中信银行","en":"China CITIC Bank","status":"current_missing","sides":[{"date":"2021-03-26","id":"1209453589.PDF","start":23,"stop":101,"kind":"operations"},{"date":"2022-03-25","id":"1212669945.PDF","start":23,"stop":100,"kind":"visual"}]},
  {"code":"300274","year":2021,"zh":"阳光电源","en":"Sungrow","status":"different_section","sides":[{"date":"2021-04-27","id":"1209813332.PDF","start":15,"stop":30,"kind":"operations"},{"date":"2022-04-20","id":"1212975100.PDF","start":14,"stop":37,"kind":"discussion"}]},
  {"code":"000816","year":2021,"zh":"智慧农业","en":"Jiangsu Nonghua","status":"different_section","sides":[{"date":"2021-04-15","id":"1209691748.PDF","start":11,"stop":24,"kind":"operations"},{"date":"2022-03-29","id":"1212711851.PDF","start":10,"stop":29,"kind":"discussion"}]},
  {"code":"300011","year":2022,"zh":"鼎汉技术","en":"Dinghan Technology","status":"candidate","sides":[{"date":"2022-03-29","id":"1212709563.PDF","start":12,"stop":57,"kind":"discussion"},{"date":"2023-04-04","id":"1216320564.PDF","start":11,"stop":59,"kind":"discussion"}]},
  {"code":"300339","year":2022,"zh":"润和软件","en":"Hoperun Software","status":"candidate","sides":[{"date":"2022-04-12","id":"1212884627.PDF","start":11,"stop":39,"kind":"discussion"},{"date":"2023-04-22","id":"1216524225.PDF","start":12,"stop":54,"kind":"discussion"}]},
  {"code":"002304","year":2022,"zh":"洋河股份","en":"Yanghe Brewery","status":"candidate","sides":[{"date":"2022-04-29","id":"1213205691.PDF","start":10,"stop":28,"kind":"discussion"},{"date":"2023-04-26","id":"1216585677.PDF","start":10,"stop":28,"kind":"discussion"}]},
  {"code":"002364","year":2023,"zh":"中恒电气","en":"Zhonhen Electric","status":"candidate","sides":[{"date":"2023-04-29","id":"1216685389.PDF","start":11,"stop":28,"kind":"discussion"},{"date":"2024-04-27","id":"1219857583.PDF","start":11,"stop":30,"kind":"discussion"}]},
  {"code":"002736","year":2023,"zh":"国信证券","en":"Guosen Securities","status":"current_missing","sides":[{"date":"2023-04-29","id":"1216688614.PDF","start":27,"stop":55,"kind":"visual"},{"date":"2024-04-17","id":"1219638359.PDF","start":32,"stop":63,"kind":"visual"}]},
  {"code":"601311","year":2023,"zh":"骆驼股份","en":"Camel Group","status":"candidate","sides":[{"date":"2023-04-21","id":"1216491044.PDF","start":10,"stop":39,"kind":"discussion"},{"date":"2024-04-19","id":"1219666482.PDF","start":11,"stop":43,"kind":"discussion"}]},
  {"code":"002737","year":2024,"zh":"葵花药业","en":"Sunflower Pharmaceutical","status":"candidate","sides":[{"date":"2024-04-26","id":"1219817999.PDF","start":11,"stop":28,"kind":"discussion"},{"date":"2025-04-25","id":"1223283259.PDF","start":11,"stop":30,"kind":"discussion"}]},
  {"code":"603556","year":2024,"zh":"海兴电力","en":"Hexing Electrical","status":"candidate","sides":[{"date":"2024-04-16","id":"1219620838.PDF","start":10,"stop":30,"kind":"discussion"},{"date":"2025-04-22","id":"1223197933.PDF","start":9,"stop":25,"kind":"discussion"}]},
  {"code":"002258","year":2024,"zh":"利尔化学","en":"Lier Chemical","status":"candidate","sides":[{"date":"2024-03-23","id":"1219386344.PDF","start":10,"stop":36,"kind":"discussion"},{"date":"2025-03-28","id":"1222921204.PDF","start":9,"stop":38,"kind":"discussion"}]},
  {"code":"000990","year":2025,"zh":"诚志股份","en":"Chengzhi","status":"candidate","sides":[{"date":"2025-03-27","id":"1222911855.PDF","start":10,"stop":44,"kind":"discussion"},{"date":"2026-04-15","id":"1225104934.PDF","start":10,"stop":43,"kind":"discussion"}]},
  {"code":"000510","year":2025,"zh":"新金路","en":"Sichuan Xinjinlu","status":"candidate","sides":[{"date":"2025-04-29","id":"1223356634.PDF","start":10,"stop":33,"kind":"discussion"},{"date":"2026-04-25","id":"1225190142.PDF","start":10,"stop":29,"kind":"discussion"}]},
  {"code":"300640","year":2025,"zh":"德艺文创","en":"Profit Cultural","status":"candidate","sides":[{"date":"2025-04-29","id":"1223372034.PDF","start":10,"stop":44,"kind":"discussion"},{"date":"2026-04-27","id":"1225175729.PDF","start":10,"stop":37,"kind":"discussion"}]}
];
export const years=[2020,2021,2022,2023,2024,2025];

export function source(doc,page) {
  return 'https://static.cninfo.com.cn/finalpage/'+doc.date+'/'+doc.id+'#page='+page;
}
export function choice(params) {
  const sample=params.get('sample')==='archive'?'archive':'audit';
  const explicit=pairs.find(r=>r.code===params.get('code'));
  const year=explicit?.year??(years.includes(Number(params.get('year')))?Number(params.get('year')):2024);
  const pair=explicit??pairs.find(r=>r.year===year);
  return {pair,year,sample};
}
export function discussionLink({pair,sample},lang) {
  return 'discussion.html?code='+pair.code+(sample==='archive'?'&sample=archive':'')+'#'+lang;
}
