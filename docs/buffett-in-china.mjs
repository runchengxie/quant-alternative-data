import {repo} from './library.mjs';
import {cases} from './buffett-cases.mjs';
import {capacity, tender} from './buffett-model.mjs';

const el = id => document.getElementById(id);
function render() {
  const zh = location.hash === '#zh';
  const pick = (en,cn) => zh ? cn : en;
  const lang = pick('en','zh');
  document.documentElement.lang = pick('en','zh-CN');
  renderAppearance(lang);
  el('switch').textContent = pick('中文','English');
  el('switch').onclick = () => location.hash = pick('zh','en');
  el('lead').textContent = pick(
    'With $1 million and no board seat, what could a minority owner collect? Start with Qingju’s old invoices and Tongli’s supplier credit. Compare three years of cash with a single year of profit.',
    '假如只有 100 万美元，也进不了董事会，普通股东能拿回多少钱？先查青矩的老账和同力的供应商账期，再看三年的现金能否支持一年的利润。');
  el('guide').textContent = pick('Read the partnership cases, valuations and sources →','读合伙人案例、估值推演与出处 →');
  el('guide').href = repo + '/blob/main/docs/buffett-in-china' + pick('', '.zh-CN') + '.md';
  el('cases').textContent = pick('27 companies · Where could the thesis fail?', '27 家公司，什么证据能推翻判断？');
  el('basis').textContent = pick(
    'Expand a company for filings. Trailing P/E to September 2026 at 31 December prices. Cash yield uses average 2023–25 operating cash less purchases of long-lived assets over year-end 2026 market value. A dash marks a loss or an unsuitable measure. These cases cannot establish excess returns.',
    '点公司看判断和公告。市盈率用截至 2026 年 9 月的滚动归母利润。现金率用 2023 至 2025 年经营现金流减购建长期资产付现的年均值，除以 2026 年末市值。横线表示亏损或指标不适用。样本不能证明超额收益。');
  el('filterLabel').textContent = pick('View','查看');
  const groups = pick(['All','First reads','Operating peers','Asset claims','Utilities','Event'],['全部','重点复核','经营对照','资产折价','公用事业','事件']);
  const filter = el('filter'), selected = filter.value || '0';
  filter.replaceChildren(...groups.map((name,i)=>new Option(name,i)));
  filter.value = selected;
  function show() {
    el('list').replaceChildren(...cases.filter(c=>!+filter.value || c.group===+filter.value).map(c=>{
      const item = document.createElement('details'), title = document.createElement('summary');
      const values = document.createElement('span'), note = document.createElement('p');
      values.textContent = pick('P/E ','市盈率 ')+c.pe+pick('  ·  Cash ','  ·  现金率 ')+c.cash;
      title.append(c.code+'　'+c.name+' ',values);
      note.textContent = pick(c.en,c.zh);
      item.append(title,note);
      c.sources.forEach((source,i)=>{
        if (!source) return;
        const [date,url] = source;
        const a = document.createElement('a');
        a.href = url;
        a.textContent = pick(['FY23','FY25','9M26'],['2023 年报','2025 年报','2026 三季报'])[i]+' ('+date+')';
        item.append(a,'　');
      });
      return item;
    }));
    el('list').firstElementChild.open = true;
  }
  filter.onchange = show;
  show();
  el('experiment').textContent = pick('What can $1 million buy?', '100 万美元能买到多少表决权？');
  el('assume').textContent = pick('Illustration in CNY at 7 per dollar. Market cap 1 billion, daily turnover 2 million, participation capped at 5%. Constant prices, no suspensions or impact.','假设每美元折 7 元，公司市值 10 亿元，日成交 200 万元，每天最多买成交额的 5%。忽略价格变化、停牌和冲击成本。');
  el('offer').textContent = pick('Rongfeng · How much of the spread survives?', '荣丰控股，价差能兑现多少？');
  el('terms').textContent = pick('The 28 December offer covers 5.01% of shares. An existing owner committed to tender that quantity. Oversubscription triggers proration. Apply the 16.58% spread over the 31 December close only to accepted shares.','12 月 28 日公布的要约覆盖总股本的 5.01%。原股东承诺申报同等数量，超额时按比例收购。相对 12 月 31 日收盘价的 16.58% 溢价，只适用于获接纳部分。');
  el('risk').textContent = pick('Scenario before costs. Set acceptance to zero for failure. Subtract trading costs and the cost of tying up capital through settlement. The scheduled deadline is 27 January 2027.','这是费前情景。把接纳率调到零可模拟失败。另扣交易费和资金占用至结算日的成本。预定截止日为 2027 年 1 月 27 日。');
  el('filing').textContent = pick('Offer document · Special notice III','要约收购报告书 · 特别提示第三项');
  function update() {
    const [w,t,m] = ['weight','take','move'].map(id=>el(id).valueAsNumber);
    const {position,stake,days} = capacity(w);
    el('allocation').textContent = pick('Capital allocated ','投入本金比例 ')+w+'%';
    el('capacity').textContent = pick('CNY '+position.toLocaleString('en')+' · '+stake.toFixed(4)+'% ownership · '+days+' trading days',position/10000+' 万元，持股 '+stake.toFixed(4)+'%，至少需要 '+days+' 个交易日');
    el('filled').textContent = pick('Accepted ','接纳比例 ')+t+'%';
    el('rest').textContent = pick('Change on remaining shares ','余股涨跌 ')+m+'%';
    el('result').textContent = pick('Gross return ','费前回报 ')+tender(t,m).toFixed(2)+'%';
  }
  document.querySelectorAll('main input').forEach(input=>input.oninput=update);
  update();
}
window.addEventListener('hashchange',render);
render();
