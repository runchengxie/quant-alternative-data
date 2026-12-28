import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {annualFilings} from '../docs/rd-annual.mjs';
import {caseLink,companies,reportsLink} from '../docs/rd-companies.mjs';
import {text} from '../docs/spending-copy.mjs';
import {caseState,closeYear,maximum,nextSales,parts,periods,sourceUrl,views} from '../docs/spending-model.mjs';

const approx=(a,b)=>assert.ok(Math.abs(a-b)<1e-12,[a,b].join(' vs '));
const lookup=(id,year,view)=>periods(id,view).find(row=>closeYear(row)===year);

test('All available scopes, including gaps, survive links and language changes',()=>{
  for(const company of Object.keys(companies)) for(const view of views(company)) {
    for(const row of periods(company,view)) for(const lang of ['zh','en']) {
      const year=closeYear(row);
      const url=new URL(caseLink(company,lang,year,view),'https://example.org/');
      const state=caseState(url.searchParams);
      assert.deepEqual(state,view==='annual'?{company,year}:{company,year,view});
      assert.equal(url.hash,'#'+lang);
      if(row.missing) {
        assert.equal(row.intensity,undefined);
        assert.equal(parts(row,row),null);
        assert.equal(nextSales(company,row),null);
      } else {
        assert.ok(text[lang].basis[row.basis]);
        assert.ok(row.intensity>=0&&row.intensity<=maximum);
      }
    }
  }
  const state=q=>caseState(new URLSearchParams(q));
  assert.deepEqual(state('company=capcom&view=admin'),{company:'capcom',year:2022,view:'admin'});
  assert.deepEqual(state('company=tencent&view=admin&year=2022'),{company:'tencent',year:2022});
  assert.deepEqual(state('company=__proto__&view=constructor&year=2016'),{company:'nintendo',year:2025});
  assert.equal(lookup('netease',2019).missing,true);
  assert.equal(lookup('netease',2019,'history').reportYear,2020);
  assert.equal(lookup('capcom',2023,'admin').missing,true);
  assert.equal(lookup('capcom',2017,'history').missing,true);
  assert.deepEqual(Object.keys(text.en).sort(),Object.keys(text.zh).filter(k=>k!=='titleParts').sort());
});

test('The original-year table has dated and located company reports with no next-year backfill',()=>{
  let n=0;
  for(const [id,{market,rows}] of Object.entries(annualFilings)) for(const [i,r] of rows.entries()) {
    n++;
    assert.equal(closeYear(r),r.reportYear);
    assert.ok(r.published>r.end);
    assert.ok(r.rdPage>0&&r.salesPage>0);
    assert.equal(r.intensity,r.rd/r.sales);
    assert.equal(nextSales(id,r)===null,closeYear(r)===2025);
    if(closeYear(r)!==2025) {
      assert.equal(nextSales(id,r).year,closeYear(r)+1);
      assert.equal(nextSales(id,r).growth,rows[i+1].sales/r.sales-1);
    }
    if(market==='HK') {
      assert.equal(r.url,undefined);
      assert.ok(r.document.toLowerCase().includes(r.published.replaceAll('-','')));
      for(const lang of ['zh','en']) assert.match(reportsLink(id,lang),/^https:\/\/(www\.tencent\.com|ir\.mi\.com|ir\.netease\.com|investor\.lenovo\.com)\//);
    } else {
      assert.equal(r.document,undefined);
      assert.equal(sourceUrl(r,r.rdPage),r.url+'#page='+r.rdPage);
    }
  }
  assert.equal(n,64);
  assert.equal(readFileSync(new URL('../docs/rd-annual.mjs',import.meta.url),'utf8').includes('hkexnews.hk'),false);
});

test('Two substitutions agree on the total. First filings, gaps and scope breaks have no change',()=>{
  let total=0;
  for(const id of Object.keys(companies)) for(const view of views(id)) {
    const rows=periods(id,view);
    for(const [i,now] of rows.entries()) {
      const last=rows[i-1],split=parts(last,now);
      if(!last||now.missing||last.missing||now.basis!==last.basis) {
        assert.equal(split,null);
        continue;
      }
      if(view==='annual') {
        total++;
        assert.ok(text.zh.reason[split.reason]&&text.en.reason[split.reason]);
      }
      approx(split.total,100*(now.intensity-last.intensity));
      approx(split.budgetFirst[0],100*(now.rd-last.rd)/last.sales);
      approx(split.salesFirst[0],100*(now.rd-last.rd)/now.sales);
      for(const [budget,sales] of [split.budgetFirst,split.salesFirst]) approx(budget+sales,split.total);
    }
  }
  assert.equal(total,56);
  assert.equal(parts(lookup('capcom',2018),lookup('capcom',2020)),null);
  assert.equal(parts(lookup('capcom',2021,'history'),lookup('capcom',2022,'history')),null);
});

test('Same-year disclosures distinguish investment from an administrative expense',()=>{
  const broad=lookup('capcom',2022), narrow=lookup('capcom',2022,'admin'), later=lookup('capcom',2022,'history');
  assert.equal(broad.rd,29862);
  assert.equal(narrow.rd,1877);
  assert.equal(narrow.rdPage,26);
  assert.equal(broad.url,narrow.url);
  assert.equal(broad.published,narrow.published);
  assert.equal(later.reportYear,2023);
  assert.equal(later.previous.rd,narrow.rd);
  assert.equal(later.rd,broad.rd);
  assert.equal(narrow.stock,(1877+.8*1461+.64*1253)/110054);
  assert.equal(later.stock,undefined);
  assert.equal(broad.stock,(29862+.8*25375+.64*25843)/110054);
  assert.equal((broad.rd/lookup('capcom',2021,'admin').rd).toFixed(2),'20.44');
  assert.equal((100*(broad.rd/lookup('capcom',2021).rd-1)).toFixed(1),'17.7');
});

test('A rise in the ratio can coexist with lower spending, and with either sign of future growth',()=>{
  const first=lookup('lenovo',2023),second=lookup('lenovo',2024);
  for(const r of [first,second,lookup('capcom',2020),lookup('nintendo',2025)]) {
    assert.equal(r.change.reason,'sales');
    assert.ok(r.change.total>0);
  }
  assert.ok(second.rd<first.rd&&first.rd>lookup('lenovo',2022).rd);
  assert.equal((100*nextSales('lenovo',first).growth).toFixed(2),'-8.21');
  assert.equal((100*nextSales('lenovo',second).growth).toFixed(2),'21.48');
  assert.equal(second.change.total.toFixed(3),'0.022');
  assert.equal(lookup('capcom',2020).change.total.toFixed(2),'4.64');
});
