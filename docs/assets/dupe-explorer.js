/* Gloss Margin 02 explorers: product neighbours, threshold explorer, ingredient inspector.
   Data: docs/data/*.json, built by research/site/export_explorer_data.py. EXPLORATORY (D49, D54). */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const money = x => x == null ? 'n/a' : '$' + (x >= 100 ? Math.round(x).toLocaleString() : x.toFixed(2));
  const pct = x => x == null ? 'n/a' : Math.round(x * 100) + '%';
  const cache = {};
  const get = f => cache[f] || (cache[f] = fetch('data/' + f).then(r => { if (!r.ok) throw new Error(f); return r.json() }));
  const lazy = (el, fn) => { if (!el) return; const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); fn().catch(err => { el.innerHTML = `<p class="note">Could not load data (${esc(err.message)}). Try reloading the page.</p>` }) } }, { rootMargin: '400px' }); io.observe(el) };
  const MEAS = { j: 'Shared ingredients (Jaccard)', t: 'Rare ingredients weigh more (TF-IDF)', r: 'Order on the label counts (rank-weighted)' };

  /* ---------- product explorer ---------- */
  lazy($('#dx'), async () => {
    const el = $('#dx');
    const [P, I, N] = await Promise.all([get('products.json'), get('ingredients.json'), get('neighbours.json')]);
    const cats = [...new Set(P.map(p => p.c))].sort();
    const st = { q: '', cat: '', m: 'j', min: 0.5, sel: Math.max(0, P.findIndex(p => p.id === el.dataset.pid)), open: null };
    const url = new URLSearchParams(location.hash.slice(1));
    if (url.has('p')) { const i = P.findIndex(p => p.id === url.get('p')); if (i >= 0) st.sel = i }
    el.innerHTML = `
<div class="ctl">
 <label>Search a product or brand<input id="dxq" type="search" autocomplete="off" placeholder="e.g. lipstick, NARS, Laguna" aria-controls="dxr"></label>
 <label>Category<select id="dxc"><option value="">All categories</option>${cats.map(c => `<option>${esc(c)}</option>`).join('')}</select></label>
</div>
<ul id="dxr" class="results" role="listbox" aria-label="Matching products"></ul>
<div class="ctl">
 <fieldset class="seg"><legend>Similarity measure</legend>${Object.entries(MEAS).map(([k, v]) => `<label><input type="radio" name="dxm" value="${k}" ${k === st.m ? 'checked' : ''}><span>${v}</span></label>`).join('')}</fieldset>
 <label>Minimum score for a match: <b id="dxv">${st.min.toFixed(2)}</b><input id="dxs" type="range" min="0.1" max="0.95" step="0.05" value="${st.min}"></label>
</div>
<div id="dxo"></div>
<p class="note">Jaccard is the main measure. The other two are shown for comparison; a first test with AI-made labels did not find a clear winner (decision D55). Scores run from 0 (nothing in common) to 1 (same list).</p>`;
    const res = $('#dxr', el), out = $('#dxo', el);
    const match = p => { const q = st.q.toLowerCase(); return (!st.cat || p.c === st.cat) && (!q || (p.b + ' ' + p.n).toLowerCase().includes(q)) };
    function list() {
      if (!st.q && !st.cat) { res.innerHTML = ''; return }
      const hits = []; for (let i = 0; i < P.length && hits.length < 40; i++) if (match(P[i])) hits.push(i);
      res.innerHTML = hits.length ? hits.map(i => `<li><button data-i="${i}" ${i === st.sel ? 'aria-current="true"' : ''}><b>${esc(P[i].b)}</b> ${esc(P[i].n)} <span class="note">${esc(P[i].c)}</span></button></li>`).join('')
        : '<li class="note">No product matches that search.</li>';
      res.querySelectorAll('button').forEach(b => b.onclick = () => { st.sel = +b.dataset.i; st.open = null; history.replaceState(null, '', '#p=' + P[st.sel].id); show() });
    }
    function unitGap(a, b) { if (a.u == null || b.u == null || a.uu !== b.uu) return null; return Math.max(a.u, b.u) / Math.min(a.u, b.u) }
    function show() {
      const a = P[st.sel], nb = (N[st.sel] || {})[st.m] || [];
      const ok = nb.filter(x => x[1] >= st.min);
      let h = `<div class="qcard"><div class="note">${esc(a.c)}${a.t && a.t !== a.c ? ' · ' + esc(a.t) : ''}</div><h3>${esc(a.b)} · ${esc(a.n)}</h3>
<div class="note">${money(a.p)}${a.s ? ' · ' + esc(a.s) : ''}${a.u != null ? ` · ${money(a.u)} ${esc(a.uu)}` : ' · no comparable unit price'} · ${a.i.length} disclosed ingredients${a.f > 1 ? ` · stands for ${a.f} same-brand variants` : ''}</div></div>`;
      if (!ok.length) h += `<div class="empty"><b>No suitable match.</b> No product from another brand in ${esc(a.c)} scores ${st.min.toFixed(2)} or more on this measure. ${nb.length ? `The closest scores ${nb[0][1].toFixed(2)}. Lower the minimum to see weaker matches, which share much less of the list.` : ''}</div>`;
      else h += `<div class="scroll"><table class="stack nbt"><thead><tr><th>#</th><th>Product from another brand</th><th class="n">Score</th><th class="n">Shared (Jaccard)</th><th class="n">Price</th><th class="n">Unit price gap</th><th></th></tr></thead><tbody>` +
        ok.map((x, k) => { const b = P[x[0]], g = unitGap(a, b); return `<tr><td class="n">${k + 1}</td><td><b>${esc(b.b)}</b><br>${esc(b.n)}<br><span class="note">${b.s ? esc(b.s) : ''}</span></td><td class="n">${x[1].toFixed(2)}</td><td class="n">${pct(x[2])}</td><td class="n">${money(b.p)}</td><td class="n">${g == null ? '<span class="note">not comparable</span>' : g.toFixed(1) + '×' + (b.u > a.u ? ' higher' : b.u < a.u ? ' lower' : '')}</td><td><button class="lnk" data-j="${x[0]}" aria-expanded="${st.open === x[0]}">Compare lists</button></td></tr>` + (st.open === x[0] ? `<tr class="cmp"><td colspan="7">${compare(a, b)}</td></tr>` : '') }).join('') + '</tbody></table></div>';
      h += `<p class="note">Unit price gap: the higher price per 100 mL or 100 g divided by the lower, shown only when both use the same unit. Listed US prices, March 2023. A high score means the disclosed lists overlap; it is not a claim that the products work the same.</p>`;
      out.innerHTML = h;
      out.querySelectorAll('button.lnk').forEach(b => b.onclick = () => { const j = +b.dataset.j; st.open = st.open === j ? null : j; show() });
      list();
    }
    function compare(a, b) {
      const A = new Set(a.i), B = new Set(b.i), sh = a.i.filter(x => B.has(x)), oa = a.i.filter(x => !B.has(x)), ob = b.i.filter(x => !A.has(x));
      const ul = (xs, t) => `<div><h4>${t} <span class="note">(${xs.length})</span></h4><ol>${xs.map(x => `<li title="used in ${I[x].u} products">${esc(I[x].n)}</li>`).join('') || '<li class="note">none</li>'}</ol></div>`;
      return `<div class="cmpg">${ul(sh, 'In both')}${ul(oa, 'Only in ' + esc(a.b))}${ul(ob, 'Only in ' + esc(b.b))}</div><p class="note">Lists in label order (roughly by amount, down to 1%). Names are the standard names after matching; open the ingredient inspector to see how a label name was mapped.</p>`;
    }
    $('#dxq', el).oninput = e => { st.q = e.target.value.trim(); list() };
    $('#dxc', el).onchange = e => { st.cat = e.target.value; list() };
    el.querySelectorAll('input[name=dxm]').forEach(r => r.onchange = () => { st.m = r.value; st.open = null; show() });
    $('#dxs', el).oninput = e => { st.min = +e.target.value; $('#dxv', el).textContent = st.min.toFixed(2); show() };
    show();
  });

  /* ---------- threshold explorer ---------- */
  lazy($('#tx'), async () => {
    const el = $('#tx'), T = await get('thresholds.json'), R = T.rows;
    let i = R.findIndex(r => r.t === 0.7);
    el.innerHTML = `<label>Count pairs as close when they share at least <b id="txv"></b> of their ingredients<input id="txs" type="range" min="0" max="${R.length - 1}" step="1" value="${i}"></label>
<div class="tiles" id="txt"></div><div class="chart" id="txc"></div>
<p class="note">All pairs: ${T.base.all_pairs.toLocaleString()} same-category pairs of products from different brands. Priced pairs: the ${T.base.priced_pairs.toLocaleString()} of them where both unit prices use the same unit. Across all priced pairs, the typical gap is ${T.base.med.toFixed(2)}× and ${pct(T.base.ge2)} differ by 2× or more.</p>`;
    const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
    function draw() {
      const r = R[i];
      $('#txv', el).textContent = Math.round(r.t * 100) + '%';
      $('#txt', el).innerHTML = `<div><b>${r.all.toLocaleString()}</b><span>pairs (all)</span></div><div><b>${r.priced.toLocaleString()}</b><span>pairs with comparable unit prices</span></div><div><b>${r.med == null ? 'n/a' : r.med.toFixed(2) + '×'}</b><span>typical unit price gap</span></div><div><b>${pct(r.ge2)}</b><span>gap 2× or more</span></div><div><b>${r.cats}</b><span>categories with a priced pair</span></div>`;
      const c = $('#txc', el), W = c.clientWidth || 700, H = 220, m = { l: 56, r: 12, t: 12, b: 34 };
      const lx = v => m.l + (W - m.l - m.r) * (v - R[0].t) / (R[R.length - 1].t - R[0].t), mx = Math.log10(R[0].all), ly = v => m.t + (H - m.t - m.b) * (1 - Math.log10(Math.max(v, 1)) / mx);
      let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Number of close pairs by cut-off, log scale">`;
      for (const g of [1, 10, 100, 1000, 10000, 100000]) if (g <= R[0].all) s += `<line x1="${m.l}" x2="${W - m.r}" y1="${ly(g)}" y2="${ly(g)}" stroke="${css('--grid')}"/><text x="${m.l - 8}" y="${ly(g) + 4}" text-anchor="end" font-size="12" fill="${css('--mute')}">${g.toLocaleString()}</text>`;
      for (const [k, col, w] of [['all', css('--chrome'), 2], ['priced', css('--pink'), 2]]) s += `<polyline fill="none" stroke="${col}" stroke-width="${w}" points="${R.map(r => lx(r.t) + ',' + ly(r[k])).join(' ')}"/>`;
      s += `<line x1="${lx(r.t)}" x2="${lx(r.t)}" y1="${m.t}" y2="${H - m.b}" stroke="${css('--ink')}" stroke-dasharray="4 3"/>`;
      for (const t of [.1, .3, .5, .7, .9]) s += `<text x="${lx(t)}" y="${H - 12}" text-anchor="middle" font-size="12" fill="${css('--mute')}">${t * 100}%</text>`;
      c.innerHTML = s + `</svg><div class="key"><span><i style="width:14px;height:2px;background:var(--chrome)"></i>All pairs</span><span><i style="width:14px;height:2px;background:var(--pink)"></i>Priced pairs</span><span>Log scale</span></div>`;
    }
    $('#txs', el).oninput = e => { i = +e.target.value; draw() };
    draw(); addEventListener('resize', draw);
    new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  });

  /* ---------- ingredient inspector ---------- */
  lazy($('#ix'), async () => {
    const el = $('#ix'), V = await get('variants.json');
    const methods = [...new Set(V.map(v => v.m))].sort(), stat = {};
    V.forEach(v => stat[v.s] = (stat[v.s] || 0) + 1);
    el.innerHTML = `<div class="ctl"><label>Label name or standard name<input id="ixq" type="search" placeholder="e.g. vitamin e, ci 77491, aqua" autocomplete="off"></label>
<label>Matching rule<select id="ixm"><option value="">All rules</option>${methods.map(m => `<option>${esc(m)}</option>`).join('')}</select></label></div>
<p class="note">${V.length.toLocaleString()} distinct label names. Check status: ${Object.entries(stat).map(([k, v]) => `${esc(k)} ${v.toLocaleString()}`).join(' · ')}.</p>
<div id="ixo"></div>`;
    const go = () => {
      const q = $('#ixq', el).value.trim().toLowerCase(), m = $('#ixm', el).value;
      const hits = V.filter(v => (!m || v.m === m) && (!q || v.o.toLowerCase().includes(q) || v.c.toLowerCase().includes(q))).slice(0, 60);
      $('#ixo', el).innerHTML = hits.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Name on the label</th><th>Standard name used</th><th>Rule</th><th>Confidence</th><th>Checked</th><th class="n">Products</th></tr></thead><tbody>${hits.map(v => `<tr><td>${esc(v.o)}</td><td>${v.o === v.c ? '<span class="note">same</span>' : esc(v.c)}</td><td>${esc(v.m)}</td><td>${esc(v.k)}</td><td>${esc(v.s)}</td><td class="n">${v.u}</td></tr>`).join('')}</tbody></table></div><p class="note">Showing up to 60 rows, most used first.</p>` : '<div class="empty">No label name matches that search.</div>';
    };
    $('#ixq', el).oninput = go; $('#ixm', el).onchange = go; go();
  });
})();
