import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8');

test('Annual forecast gains reproduce both public summaries and the cash figure in both READMEs', () => {
  const source = read('docs/decade-data.js').trim();
  const studies = JSON.parse(source.slice(source.indexOf('['), source.lastIndexOf(']') + 1));
  assert.equal(studies.length, 2);
  for (const [index, {rows, summary}] of studies.entries()) {
    const gains = rows.map(row => row.gain).filter(value => value !== null);
    assert.ok(gains.every(Number.isFinite));
    assert.equal(gains.length, [6, 2][index]);
    assert.equal(summary.windows, gains.length);
    const mean = gains.reduce((sum, gain) => sum + gain, 0) / gains.length;
    assert.ok(Math.abs(mean - summary.gain) < 1e-12);
    if (index === 0) {
      const points = (100 * mean).toFixed(3);
      assert.ok(read('README.md').includes(points + ' percentage points'));
      assert.ok(read('README.zh-CN.md').includes(points + ' 个百分点'));
    }
  }
});
