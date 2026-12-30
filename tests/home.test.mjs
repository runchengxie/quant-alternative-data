import {test} from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
import {industries, library, findTopics, mapLink, topic, repo} from '../docs/library.mjs';
import {layout, projection} from '../docs/orbit.mjs';

for(const lang of ['zh','en']) {
  test('Every topic opens an existing localized page · '+lang,()=>{
    for(const key of Object.keys(library)) {
      const {name,href,external}=topic(key,lang);
      assert.ok(name);
      if(external) {
        assert.ok(href.startsWith(repo+'/blob/main/docs/'));
        assert.equal(href.endsWith('.zh-CN.md'),lang==='zh');
        assert.ok(existsSync(href.slice((repo+'/blob/main/').length)),href);
      } else {
        assert.ok(href.endsWith('#'+lang));
        const path=href.split(/[?#]/)[0];
        const source=readFileSync('docs/'+path,'utf8');
        assert.match(source,/src="navigation\.mjs(?:\?v=[a-f0-9]{12})?"/);
        assert.match(source,/id="switch"/);
      }
    }
  });
  test('Cross-language search and deep links · '+lang,()=>{
    for(const q of ['300666','江丰电子','KFMI','kfmi 半导体']) {
      assert.equal(findTopics(q,lang)[0].href,'galaxy.html?sector=chips&company=300666#'+lang);
    }
    assert.equal(findTopics('300503',lang)[0].href,'coverage.html?code=300503#'+lang);
    for (const q of ['000926','福星股份','Hubei Fuxing']) {
      assert.equal(findTopics(q,lang)[0].href,'coverage.html?code=000926#'+lang);
    }
    for(const count of ['11457','11458'])
      assert.equal(findTopics(count,lang)[0].href,'coverage.html#'+lang);
    assert.equal(findTopics('301396',lang)[0].key,'dateReview');
    assert.equal(findTopics('R&D',lang)[0].key,'rd');
    assert.equal(findTopics('现金流',lang)[0].key,'cash');
    assert.deepEqual(findTopics('<img src=x>',lang),[]);
    assert.equal(findTopics('2330',lang)[0].href,mapLink('chips',lang,'tsmc'));
    for(const {id,view} of industries) {
      for (const n of view.nodes) {
        const href=mapLink(id,lang,n.id);
        const u=new URL(href,'https://example.org/');
        assert.equal(u.searchParams.get('company'),n.id);
        assert.ok(findTopics(n[lang],lang).some(item=>item.href===href),n.id);
      }
    }
  });
  test('Only disclosed relationships in the 3D preview · '+lang,()=>{
    let links=0;
    const reports=new Set();
    for (const sector of industries) {
      const {view}=sector;
      links+=view.active(0).length;
      view.reports.forEach(r=>reports.add(r.sha));
      for(const [yaw,pitch] of [[0,0],[1.7,-1.28],[-1,.6]]) {
        const {points,edges}=projection(sector,yaw,pitch);
        const ids=new Set(points.map(p=>p.id));
        assert.deepEqual(edges,view.active(0));
        for (const [a,b,refs] of edges) {
          assert.ok(ids.has(a)&&ids.has(b)&&refs.length);
        }
        assert.ok(points.every(p=>p.degree>0 && Math.abs(p.x)<215 && Math.abs(p.y)<190));
        for (const compact of [true,false]) {
          const boxes=[...layout(points,lang,compact).values()];
          assert.ok(boxes.length);
          boxes.forEach((b,i)=>{
            assert.ok(b.x>=-310 && b.x+b.w<=310 && b.y>=-215 && b.y+b.h<=215);
            assert.ok(boxes.slice(i+1).every(a=>a.x+a.w<=b.x || a.x>=b.x+b.w || a.y+a.h<=b.y || a.y>=b.y+b.h));
          });
        }
      }
    }
    assert.deepEqual([industries.length,reports.size,links],[10,75,115]);
  });
}
