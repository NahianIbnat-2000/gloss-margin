/* Gloss Margin 06: valuation maths shared by the Buying the Brand page and the tests (tests/js/valuation.test.js).
   All outputs are HYPOTHETICAL: they follow the user's inputs, not company forecasts. */
(function (root) {
  'use strict';
  // growth fades linearly from g1 in year 1 to gl in year 5, then stays at gl
  const growth = (o, t) => (t <= 5 ? o.g1 + (o.gl - o.g1) * (t - 1) / 4 : o.gl);

  // PV of a 15-year straight-line tax deduction per 1 of value, at the discount rate
  function tabFactor(o) {
    let pv = 0;
    for (let t = 1; t <= 15; t++) pv += (1 / 15) / Math.pow(1 + o.disc / 100, t);
    return 1 / (1 - o.tax / 100 * pv);
  }

  // year-by-year relief-from-royalty schedule; survival(t) is the founder-retention probability (default 1)
  function schedule(o, survival) {
    const rows = []; let R = o.R0, cum = 0;
    for (let t = 1; t <= o.life; t++) {
      const g = growth(o, t); R *= 1 + g / 100;
      const keep = survival ? survival(t) : 1;
      const royalty = R * o.roy / 100 * keep, after = royalty * (1 - o.tax / 100), df = 1 / Math.pow(1 + o.disc / 100, t), pv = after * df;
      cum += pv;
      rows.push({ year: t, growth: g, sales: R, keep, royalty, after_tax: after, discount_factor: df, pv, cumulative: cum });
    }
    return rows;
  }

  function value(o, survival) {
    const v = schedule(o, survival).reduce((a, r) => a + r.pv, 0);
    return o.tab ? v * tabFactor(o) : v;
  }

  // solve value(o with key = x) = target for x in [lo, hi] by bisection; value must be monotone in x
  function solve(o, key, target, lo, hi) {
    const f = x => value({ ...o, [key]: x }) - target;
    let a = lo, b = hi, fa = f(a), fb = f(b);
    if (fa * fb > 0) return null;
    for (let i = 0; i < 80; i++) {
      const m = (a + b) / 2, fm = f(m);
      if (fa * fm <= 0) { b = m; fb = fm } else { a = m; fa = fm }
    }
    return (a + b) / 2;
  }

  // straight-line amortisation of a booked intangible
  function amortisation(amount, years, horizon) {
    const per = amount / years, rows = [];
    for (let t = 1; t <= (horizon || years); t++) {
      const exp = t <= years ? per : 0;
      rows.push({ year: t, expense: exp, closing: Math.max(0, amount - per * Math.min(t, years)) });
    }
    return rows;
  }

  // founder dependency (hypothetical): each year the founder leaves with probability h; if gone, sales tied to the
  // brand fall by `drop` share for good. Expected royalty share kept in year t: S_t + (1 - S_t)(1 - drop), S_t = (1-h)^t.
  const founderSurvival = (h, drop) => t => { const s = Math.pow(1 - h, t); return s + (1 - s) * (1 - drop) };

  function toCSV(rows) {
    if (!rows.length) return '';
    const k = Object.keys(rows[0]);
    return k.join(',') + '\n' + rows.map(r => k.map(c => typeof r[c] === 'number' ? +r[c].toFixed(6) : r[c]).join(',')).join('\n') + '\n';
  }

  const api = { growth, tabFactor, schedule, value, solve, amortisation, founderSurvival, toCSV };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.GMVal = api;
})(typeof window !== 'undefined' ? window : globalThis);
