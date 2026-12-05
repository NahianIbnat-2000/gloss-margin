// Maths tests for docs/assets/valuation.js. Run: node --test tests/js/
const test = require('node:test');
const assert = require('node:assert/strict');
const V = require('../../docs/assets/valuation.js');
const base = { R0: 100, roy: 5, disc: 10, g1: 0, gl: 0, life: 10, tax: 25, tab: false };
const close = (a, b, tol = 1e-9) => assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} vs ${b}`);

test('zero growth equals an annuity', () => {
  const c = 100 * 0.05 * 0.75, r = 0.10, n = 10;
  close(V.value(base), c * (1 - Math.pow(1 + r, -n)) / r);
});

test('constant growth equals a growing annuity', () => {
  const o = { ...base, g1: 4, gl: 4 }, g = 0.04, r = 0.10, c1 = 100 * 1.04 * 0.05 * 0.75;
  close(V.value(o), c1 / (r - g) * (1 - Math.pow((1 + g) / (1 + r), 10)));
});

test('value is linear in royalty and in starting sales', () => {
  close(V.value({ ...base, roy: 10 }), 2 * V.value(base));
  close(V.value({ ...base, R0: 300 }), 3 * V.value(base));
});

test('growth fades linearly to the long-run rate by year 5', () => {
  const o = { ...base, g1: 20, gl: 4 };
  assert.deepEqual([1, 2, 3, 4, 5, 6].map(t => V.growth(o, t)), [20, 16, 12, 8, 4, 4]);
});

test('tax amortisation factor matches its definition', () => {
  let pv = 0; for (let t = 1; t <= 15; t++) pv += (1 / 15) / Math.pow(1.1, t);
  close(V.tabFactor(base), 1 / (1 - 0.25 * pv));
  close(V.value({ ...base, tab: true }), V.value(base) * V.tabFactor(base));
});

test('schedule sums to the value and is consistent row by row', () => {
  const o = { ...base, g1: 15, gl: 3 }, s = V.schedule(o);
  close(s.reduce((a, r) => a + r.pv, 0), V.value(o));
  close(s[s.length - 1].cumulative, V.value(o));
  for (const r of s) close(r.pv, r.sales * 0.05 * 0.75 * r.discount_factor);
});

test('reverse solver recovers the input', () => {
  const o = { ...base, g1: 15, gl: 3 }, target = V.value({ ...o, roy: 7.3 });
  close(V.solve(o, 'roy', target, 0.01, 50), 7.3, 1e-6);
  const t2 = V.value({ ...o, disc: 13.7 });
  close(V.solve(o, 'disc', t2, 1, 40), 13.7, 1e-6);
  assert.equal(V.solve(o, 'roy', 1e9, 0.01, 50), null);
});

test('amortisation is straight line and ends at zero', () => {
  const a = V.amortisation(276.3, 15, 20);
  close(a[0].expense, 18.42); close(a[14].closing, 0); assert.equal(a[19].expense, 0);
  close(a.reduce((s, r) => s + r.expense, 0), 276.3);
});

test('founder dependency: no risk changes nothing, certain loss scales by (1 - drop)', () => {
  close(V.value(base, V.founderSurvival(0, 0.5)), V.value(base));
  close(V.value(base, V.founderSurvival(1, 0.4)), 0.6 * V.value(base));
  const s = V.founderSurvival(0.1, 0.5);
  close(s(1), 0.9 + 0.1 * 0.5);
});

test('CSV has a header and one row per year', () => {
  const csv = V.toCSV(V.schedule(base)).trim().split('\n');
  assert.equal(csv.length, 11); assert.ok(csv[0].startsWith('year,growth,sales'));
});
