/* Gloss Margin 05 lab. Data: docs/data/price_lab.json (research/site/build_price_architect.py). Associations only. */
(() => {
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const pct = b => (Math.exp(b) - 1) * 100;
  const fmt = (t, b) => t === 'lsize' ? b.toFixed(3) : (pct(b) >= 0 ? '+' : '') + pct(b).toFixed(0) + '%';
  let D;
  const redraws = [];
  const redraw = () => redraws.forEach(f => f());

  function ci(el, rows, isEl) { // rows: [{label, sub, b, lo, hi, strong}]
    const W = el.clientWidth || 800, rh = 34, m = { l: Math.min(250, W * .42), r: 64, t: 20, b: 26 }, H = m.t + m.b + rh * rows.length;
    const vals = rows.flatMap(r => [r.lo, r.hi]).map(v => isEl ? v : pct(v));
    let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals); const pad = (hi - lo) * .06; lo -= pad; hi += pad;
    const x = v => m.l + (W - m.l - m.r) * ((isEl ? v : pct(v)) - lo) / (hi - lo), x0 = m.l + (W - m.l - m.r) * (0 - lo) / (hi - lo);
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Estimates with 95% confidence intervals">`;
    const step = (hi - lo) > 80 ? 20 : (hi - lo) > 30 ? 10 : (hi - lo) > 4 ? 1 : .1;
    for (let g = Math.ceil(lo / step) * step; g <= hi; g += step) { const gx = m.l + (W - m.l - m.r) * (g - lo) / (hi - lo); s += `<line x1="${gx}" x2="${gx}" y1="${m.t}" y2="${H - m.b}" stroke="${css('--grid')}"/><text x="${gx}" y="${H - 8}" text-anchor="middle" font-size="11.5" fill="${css('--mute')}">${isEl ? g.toFixed(step < 1 ? 1 : 0) : (g > 0 ? '+' : '') + g.toFixed(0) + '%'}</text>` }
    s += `<line x1="${x0}" x2="${x0}" y1="${m.t - 6}" y2="${H - m.b}" stroke="${css('--ink')}" stroke-width="1.5"/>`;
    rows.forEach((r, i) => {
      const y = m.t + i * rh + rh / 2, sig = r.lo > 0 || r.hi < 0 || isEl, col = sig ? css('--pink') : css('--chrome');
      s += `<text x="${m.l - 10}" y="${y - (r.sub ? 2 : -4)}" text-anchor="end" font-size="13" font-weight="${r.strong ? 600 : 400}" fill="${css('--ink')}">${esc(r.label)}</text>`;
      if (r.sub) s += `<text x="${m.l - 10}" y="${y + 12}" text-anchor="end" font-size="11.5" fill="${css('--mute')}">${esc(r.sub)}</text>`;
      s += `<line x1="${x(r.lo)}" x2="${x(r.hi)}" y1="${y}" y2="${y}" stroke="${col}" stroke-width="3" stroke-linecap="round"/><circle cx="${x(r.b)}" cy="${y}" r="6" fill="${col}" stroke="${css('--bg')}" stroke-width="2"><title>${esc(r.label)}: ${r.tip}</title></circle>`;
      s += `<text x="${W - m.r + 8}" y="${y + 4}" font-size="12.5" fill="${css('--ink')}" font-variant-numeric="tabular-nums">${r.val}</text>`;
    });
    el.innerHTML = s + '</svg>';
  }

  function specs() {
    const el = $('#sx'), S = D.specs.specs, L = D.specs.labels, terms = Object.keys(S[0].coefs);
    let t = 'anti_aging';
    el.innerHTML = `<div class="ctl"><label>Result<select id="sxt">${terms.map(k => `<option value="${k}" ${k === t ? 'selected' : ''}>${esc(L[k] || k)}</option>`).join('')}</select></label></div><div class="chart" id="sxc"></div><div class="scroll"><table class="stack" id="sxtab"></table></div>`;
    const draw = () => {
      const isEl = t === 'lsize';
      const rows = S.map((s, i) => { const c = s.coefs[t]; return c && { label: s.name, sub: `n = ${s.n.toLocaleString()} · ${s.brands} brands`, b: isEl ? c.b : c.b, lo: c.lo, hi: c.hi, strong: i === 0, val: fmt(t, c.b), tip: `${fmt(t, c.b)} (95% CI ${fmt(t, c.lo)} to ${fmt(t, c.hi)})` } }).filter(Boolean);
      ci($('#sxc'), rows, isEl);
      $('#sxtab').innerHTML = `<thead><tr><th>Model</th><th class="n">Estimate</th><th class="n">95% CI</th><th class="n">p</th><th class="n">N</th><th class="n">Cells</th><th class="n">R²</th><th>What changes</th></tr></thead><tbody>${S.map(s => { const c = s.coefs[t]; return c ? `<tr><td>${esc(s.name)}</td><td class="n">${fmt(t, c.b)}</td><td class="n">${fmt(t, c.lo)} to ${fmt(t, c.hi)}</td><td class="n">${c.p < .001 ? '<0.001' : c.p.toFixed(3)}</td><td class="n">${s.n.toLocaleString()}</td><td class="n">${s.cells}</td><td class="n">${s.r2}</td><td class="note">${esc(s.note)}</td></tr>` : '' }).join('')}</tbody>`;
    };
    $('#sxt').onchange = e => { t = e.target.value; draw() };
    draw(); redraws.push(draw);
  }

  function forest() {
    const el = $('#fx'), S = D.specs.specs, L = D.specs.labels;
    let k = 0;
    el.innerHTML = `<div class="ctl"><label>Model<select id="fxs">${S.map((s, i) => `<option value="${i}">${esc(s.name)}</option>`).join('')}</select></label></div><div class="chart" id="fxc"></div><p class="note" id="fxn"></p>`;
    const draw = () => {
      const s = S[k], rows = Object.entries(s.coefs).filter(([t]) => t !== 'lsize').map(([t, c]) => ({ label: L[t] || t, b: c.b, lo: c.lo, hi: c.hi, val: fmt(t, c.b), tip: `${fmt(t, c.b)} (95% CI ${fmt(t, c.lo)} to ${fmt(t, c.hi)})` }));
      ci($('#fxc'), rows, false);
      $('#fxn').textContent = `${s.name}: n = ${s.n.toLocaleString()}, ${s.brands} brands, ${s.cells} category-unit cells, R² = ${s.r2}. Size elasticity ${s.coefs.lsize.b.toFixed(3)} (95% CI ${s.coefs.lsize.lo.toFixed(3)} to ${s.coefs.lsize.hi.toFixed(3)}). R² is high mainly because category-unit effects absorb most variation.`;
    };
    $('#fxs').onchange = e => { k = +e.target.value; draw() };
    draw(); redraws.push(draw);
  }

  function diagnostics() {
    const g = D.specs.diagnostics;
    const draw = () => {
      let el = $('#dh'), W = el.clientWidth || 500, H = 220, m = { l: 40, r: 8, t: 10, b: 28 }, C = g.resid_hist.counts, E = g.resid_hist.edges, mx = Math.max(...C);
      const x = v => m.l + (W - m.l - m.r) * (v - E[0]) / (E[E.length - 1] - E[0]), y = v => m.t + (H - m.t - m.b) * (1 - v / mx);
      let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Histogram of residuals">`;
      C.forEach((c, i) => s += `<rect x="${x(E[i]) + 1}" y="${y(c)}" width="${Math.max(1, x(E[i + 1]) - x(E[i]) - 2)}" height="${y(0) - y(c)}" rx="2" fill="${css('--pink')}"><title>${E[i]} to ${E[i + 1]}: ${c} products</title></rect>`);
      for (const t of [-2, -1, 0, 1, 2]) if (t >= E[0] && t <= E[E.length - 1]) s += `<text x="${x(t)}" y="${H - 8}" text-anchor="middle" font-size="11.5" fill="${css('--mute')}">${t}</text>`;
      el.innerHTML = s + '</svg>';
      $('#dhn').textContent = `Residual SD ${g.resid_sd} on the log scale (about ×${Math.exp(g.resid_sd).toFixed(2)} either way), skew ${g.skew}, excess kurtosis ${g.kurtosis}. ${Math.round(g.share_resid_variance_between_brands * 100)}% of the residual variance is shared within brands: brand is the main thing the model leaves out, which is why brand-clustered errors are used.`;
      el = $('#dq'); W = el.clientWidth || 500; const Q = g.qq, lim = Math.max(...Q.flat().map(Math.abs)), sc = v => (v + lim) / (2 * lim);
      const px = v => m.l + (W - m.l - m.r) * sc(v), py = v => m.t + (H - m.t - m.b) * (1 - sc(v));
      s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Quantile plot of residuals against a normal distribution"><line x1="${px(-lim)}" y1="${py(-lim)}" x2="${px(lim)}" y2="${py(lim)}" stroke="${css('--chrome')}" stroke-width="2"/>`;
      Q.forEach(q => s += `<circle cx="${px(q[0])}" cy="${py(q[1])}" r="4" fill="${css('--pink')}"/>`);
      s += `<text x="${(W + m.l) / 2}" y="${H - 6}" text-anchor="middle" font-size="11.5" fill="${css('--mute')}">Normal quantile</text><text x="12" y="${H / 2}" font-size="11.5" fill="${css('--mute')}" transform="rotate(-90 12 ${H / 2})" text-anchor="middle">Residual quantile</text>`;
      el.innerHTML = s + '</svg>';
    };
    const L = D.specs.labels;
    $('#dv').innerHTML = `<div class="scroll"><table class="stack"><thead><tr><th>Variable</th><th class="n">Variance inflation factor</th></tr></thead><tbody>${Object.entries(g.vif).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<tr><td>${esc(L[k] || k)}</td><td class="n">${v}</td></tr>`).join('')}</tbody></table></div><p class="note">Values near 1 mean a variable is not much explained by the others. Size is higher because category-unit cells differ in typical pack size; the size estimate is still precise (narrow interval).</p>`;
    draw(); redraws.push(draw);
  }

  function boxes() {
    const draw = () => {
      const el = $('#bx'), R = D.specs.distributions.slice(0, 16), W = el.clientWidth || 900, rh = 26, m = { l: Math.min(260, W * .45), r: 20, t: 8, b: 26 }, H = m.t + m.b + rh * R.length;
      const all = R.flatMap(r => r.q), lo = Math.log10(Math.min(...all)), hi = Math.log10(Math.max(...all)), x = v => m.l + (W - m.l - m.r) * (Math.log10(v) - lo) / (hi - lo);
      let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Unit price spread by category">`;
      for (const g of [1, 3, 10, 30, 100, 300, 1000, 3000]) if (Math.log10(g) >= lo && Math.log10(g) <= hi) s += `<line x1="${x(g)}" x2="${x(g)}" y1="${m.t}" y2="${H - m.b}" stroke="${css('--grid')}"/><text x="${x(g)}" y="${H - 8}" text-anchor="middle" font-size="11.5" fill="${css('--mute')}">$${g.toLocaleString()}</text>`;
      R.forEach((r, i) => { const y = m.t + i * rh + rh / 2, [a, b, c, d, e] = r.q;
        s += `<text x="${m.l - 10}" y="${y + 4}" text-anchor="end" font-size="12.5" fill="${css('--ink')}">${esc(r.cell.replace(' | ', ', per 100 '))}</text><rect x="${x(a)}" y="${y - 4}" width="${x(e) - x(a)}" height="8" rx="4" fill="${css('--tint') || '#F5B8CB'}" opacity=".55"/><rect x="${x(b)}" y="${y - 7}" width="${x(d) - x(b)}" height="14" rx="4" fill="${css('--pink')}"/><line x1="${x(c)}" x2="${x(c)}" y1="${y - 10}" y2="${y + 10}" stroke="${css('--ink')}" stroke-width="2"/><rect x="0" y="${y - rh / 2}" width="${W}" height="${rh}" fill="transparent"><title>${esc(r.cell)}: ${r.n} products, ${r.brands} brands. 5th $${a}, 25th $${b}, median $${c}, 75th $${d}, 95th $${e}</title></rect>` });
      el.innerHTML = s + '</svg>';
    };
    draw(); redraws.push(draw);
  }

  function brands() {
    const el = $('#ix'), B = D.brands;
    el.innerHTML = `<div class="ctl"><label>Find a brand<input id="ixq" type="search" placeholder="e.g. Fenty" autocomplete="off"></label><label>Show<select id="ixf"><option value="">All ${B.length} brands</option><option value="c">Celebrity-founded only</option><option value="5">Brands with 5+ products</option></select></label></div><div class="scroll" style="max-height:420px"><table class="stack" id="ixt"></table></div>`;
    const go = () => {
      const q = $('#ixq').value.toLowerCase(), f = $('#ixf').value;
      const R = B.filter(b => (!q || b[0].toLowerCase().includes(q)) && (f !== 'c' || b[3]) && (f !== '5' || b[2] >= 5));
      $('#ixt').innerHTML = `<thead><tr><th>Rank</th><th>Brand</th><th class="n">Price level</th><th class="n">Products</th><th>Group (verified)</th></tr></thead><tbody>${R.map(b => `<tr><td class="n">${B.indexOf(b) + 1}</td><td>${esc(b[0])}${b[3] ? ' <span class="note">celebrity-founded</span>' : ''}</td><td class="n">${b[1].toFixed(2)}×</td><td class="n">${b[2]}${b[2] < 5 ? ' <span class="note">few</span>' : ''}</td><td>${esc(b[4]) || '<span class="note">not verified</span>'}</td></tr>`).join('') || '<tr><td colspan="5">No brand matches.</td></tr>'}</tbody>`;
    };
    $('#ixq').oninput = go; $('#ixf').onchange = go; go();
  }

  function bench() {
    const el = $('#bm'), BM = D.specs.benchmark, L = D.specs.labels, cells = Object.keys(BM.cells).sort();
    const tags = ['vegan', 'cruelty_free', 'clean_sephora', 'fragrance_free', 'hyaluronic', 'vitamin_c', 'anti_aging'];
    let c = cells.find(x => x.startsWith('Moisturizers')) || cells[0];
    el.innerHTML = `<div class="ctl"><label>Category and unit<select id="bmc">${cells.map(k => `<option ${k === c ? 'selected' : ''}>${esc(k)}</option>`).join('')}</select></label><label>Pack size: <b id="bmv"></b><input id="bms" type="range" step="0.1"></label></div>
<fieldset class="seg"><legend>Tags</legend>${tags.map(t => `<label><input type="checkbox" value="${t}"><span>${esc(L[t])}</span></label>`).join('')}</fieldset><div id="bmo" aria-live="polite" style="margin-top:14px"></div>`;
    const setRange = () => { const z = BM.cells[c].size, r = $('#bms'); r.min = Math.max(.1, z[0] / 2); r.max = z[2] * 1.5; r.value = z[1]; };
    const go = () => {
      const z = BM.cells[c], s = +$('#bms').value, unit = z.unit;
      $('#bmv').textContent = `${s} ${unit === 'ml' || unit === 'mL' ? 'mL' : unit}`;
      let lp = z.a + BM.b.lsize * Math.log(s);
      el.querySelectorAll('.seg input:checked').forEach(i => lp += BM.b[i.value] || 0);
      const p = Math.exp(lp), lo = Math.exp(lp - 1.96 * BM.sd), hi = Math.exp(lp + 1.96 * BM.sd), out = s < z.size[0] || s > z.size[2];
      $('#bmo').innerHTML = `<div class="tiles"><div><b>$${p.toFixed(2)}</b><span>model's middle estimate per 100 ${esc(unit)}, typical brand</span></div><div><b>$${(p * s / 100).toFixed(2)}</b><span>for the whole pack</span></div><div><b>$${lo.toFixed(0)}–$${hi.toFixed(0)}</b><span>95% prediction interval per 100 ${esc(unit)}</span></div></div>
<p class="note">${z.n} products in this cell. ${out ? '<b>Size is outside the middle 80% of this cell</b>, so the model is extrapolating. ' : ''}The interval uses the residual spread only and ignores uncertainty in the estimates, so it is too narrow if anything. Its width shows how much brands differ. Other features are held at "no" (not online-only, not exclusive, not new, no verified owner, not celebrity-founded).</p>`;
    };
    $('#bmc').onchange = e => { c = e.target.value; setRange(); go() };
    $('#bms').oninput = go; el.querySelectorAll('.seg input').forEach(i => i.onchange = go);
    setRange(); go();
  }

  fetch('data/price_lab.json').then(r => r.json()).then(j => {
    D = j; specs(); forest(); diagnostics(); boxes(); brands(); bench();
    addEventListener('resize', redraw);
    new MutationObserver(redraw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  }).catch(e => { $('#sx').innerHTML = `<p class="note">Could not load data (${esc(e.message)}).</p>` });
})();
