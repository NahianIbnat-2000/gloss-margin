/* Gloss Margin 03 explorers: brand map (search, filters, ownership overlay, edge evidence, brand table) and
   product view (category kNN graphs with stability). Data: docs/data/network.json. EXPLORATORY (D49, D54). */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const dark = () => document.documentElement.dataset.theme === 'dark';
  let dataP = null;
  const data = () => dataP || (dataP = fetch('data/network.json').then(r => { if (!r.ok) throw new Error('network.json'); return r.json() }));
  const lazy = (el, fn) => { if (!el) return; const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); fn().catch(err => el.innerHTML = `<p class="note">Could not load data (${esc(err.message)}).</p>`) } }, { rootMargin: '400px' }); io.observe(el) };
  // categorical slots validated on the site surfaces (scripts/validate_palette.js, light #FFF8EF / dark #151112)
  const GROUPS = [["LVMH Moët Hennessy Louis Vuitton SE", 'LVMH'], ["L'Oréal S.A.", "L'Oréal"], ['The Estée Lauder Companies Inc.', 'Estée Lauder']];
  const PAL = { light: ['#257de0', '#f47230', '#00b894', '#f2a600'], dark: ['#338ced', '#e76624', '#00a888', '#d28e05'] };
  const VERIFIED = new Set(['controlling ownership', 'full ownership']);
  function owner(n) {
    if (!n.group || !n.rel) return { k: 'u', label: 'Ownership unresolved', slot: -1 };
    if (!VERIFIED.has(n.rel) && n.rel !== 'licensing arrangement') return { k: 'u', label: `Group recorded (${n.group}), relationship unresolved`, slot: -1 };
    const i = GROUPS.findIndex(g => g[0] === n.group), slot = i < 0 ? 3 : i;
    return { k: n.rel === 'licensing arrangement' ? 'l' : 'v', label: (n.rel === 'licensing arrangement' ? 'Licence from ' : 'Controlled by ') + n.group, slot };
  }

  /* ---------- brand view ---------- */
  lazy($('#bx'), async () => {
    const el = $('#bx'), D = await data(), B = D.brand;
    const st = { q: '', minPairs: 1, minJ: 0.5, own: false, sel: null, edge: null };
    el.innerHTML = `<div class="ctl">
 <label>Find a brand<input id="bxq" type="search" list="bxl" autocomplete="off" placeholder="e.g. NARS"><datalist id="bxl">${B.nodes.map(n => `<option value="${esc(n.name)}">`).join('')}</datalist></label>
 <label>Minimum product pairs per link: <b id="bxpv">1</b><input id="bxp" type="range" min="1" max="6" step="1" value="1"></label>
 <label>Minimum ingredient overlap of a pair: <b id="bxjv">50%</b><input id="bxj" type="range" min="0.5" max="0.95" step="0.05" value="0.5"></label>
 <label class="chk"><input id="bxo" type="checkbox"> Colour brands by verified owner (March 2023)</label>
</div>
<div class="chart" id="bxc"></div><div id="bxk" class="key"></div>
<div id="bxd" aria-live="polite"></div>
<details class="tbl"><summary>Table of all ${B.nodes.length} linked brands</summary><div class="scroll"><table class="stack" id="bxt"></table></div>
<p class="note">Links per 10 products adjusts for range: a brand with many products in many categories has more chances to link. Product counts are in the comparison sample after same-brand families were merged.</p></details>`;
    const N = Object.fromEntries(B.nodes.map(n => [n.name, n]));
    const edges = () => B.edges.map(e => { const ps = e.pairs.filter(p => p[3] >= st.minJ); return { ...e, ps } }).filter(e => e.ps.length >= st.minPairs);
    function draw() {
      const E = edges(), adj = {}; E.forEach(e => { (adj[e.u] = adj[e.u] || []).push(e); (adj[e.v] = adj[e.v] || []).push(e) });
      const c = $('#bxc', el), W = c.clientWidth || 900, H = Math.min(640, Math.max(380, W * .62)), p = 26, pal = PAL[dark() ? 'dark' : 'light'];
      const X = n => p + n.x * (W - 2 * p), Y = n => p + n.y * (H - 2 * p);
      const focus = st.sel ? new Set([st.sel, ...(adj[st.sel] || []).map(e => e.u === st.sel ? e.v : e.u)]) : null;
      let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Brands linked by products with overlapping ingredient lists">`;
      E.forEach((e, i) => { const on = !focus || e.u === st.sel || e.v === st.sel; s += `<line x1="${X(N[e.u])}" y1="${Y(N[e.u])}" x2="${X(N[e.v])}" y2="${Y(N[e.v])}" stroke="${on && focus ? css('--ink') : css('--chrome')}" stroke-opacity="${on ? 1 : .12}" stroke-width="${Math.min(1 + e.ps.length * .8, 5)}" stroke-linecap="round"/><line class="eh" data-i="${i}" x1="${X(N[e.u])}" y1="${Y(N[e.u])}" x2="${X(N[e.v])}" y2="${Y(N[e.v])}" stroke="transparent" stroke-width="10"><title>${esc(e.u)} – ${esc(e.v)}: ${e.ps.length} pairs. Click for the pairs.</title></line>` });
      const live = new Set(E.flatMap(e => [e.u, e.v]));
      B.nodes.forEach(n => {
        const deg = (adj[n.name] || []).length, r = 3.5 + Math.sqrt(deg) * 1.9, o = owner(n), on = (!focus || focus.has(n.name)) && live.has(n.name);
        const fill = !st.own ? css('--pink') : o.k === 'u' ? css('--chrome') : o.k === 'l' ? css('--bg') : pal[o.slot];
        const stroke = st.own && o.k === 'l' ? pal[o.slot] : css('--bg');
        s += `<circle class="bn" data-n="${esc(n.name)}" tabindex="0" role="button" aria-label="${esc(n.name)}, ${deg} linked brands" cx="${X(n)}" cy="${Y(n)}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${st.own && o.k === 'l' ? 2.5 : 2}" opacity="${on ? 1 : .15}"><title>${esc(n.name)} · ${deg} linked brands${st.own ? ' · ' + esc(o.label) : ''}</title></circle>`;
      });
      const lab = st.sel ? [N[st.sel]] : [...B.nodes].filter(n => live.has(n.name)).sort((a, b) => (adj[b.name] || []).length - (adj[a.name] || []).length).slice(0, W > 520 ? 10 : 0);
      const boxes = []; lab.forEach(n => { const w = n.name.length * 6.6, bx = X(n) - w / 2, by = Y(n) - 26; if (!st.sel && boxes.some(b => bx < b[0] + b[2] + 4 && b[0] < bx + w + 4 && Math.abs(b[1] - by) < 16)) return; boxes.push([bx, by, w]); s += `<text x="${X(n)}" y="${Y(n) - 12}" text-anchor="middle" font-size="11.5" font-weight="600" fill="${css('--ink')}" paint-order="stroke" stroke="${css('--bg')}" stroke-width="3.5" stroke-linejoin="round" pointer-events="none">${esc(n.name)}</text>` });
      c.innerHTML = s + '</svg>';
      $('#bxk', el).innerHTML = st.own ? [...GROUPS.map((g, i) => [g[1], pal[i]]), ['Other verified group', pal[3]]].map(([t, col]) => `<span><i style="width:11px;height:11px;border-radius:50%;background:${col}"></i>${esc(t)}</span>`).join('') +
        `<span><i style="width:11px;height:11px;border-radius:50%;border:2.5px solid ${pal[0]};box-sizing:border-box"></i>Licence (ring in the owner's colour)</span><span><i style="width:11px;height:11px;border-radius:50%;background:var(--chrome)"></i>Unresolved or not verified</span>`
        : `<span>${E.length} links, ${live.size} brands shown. Click a brand for its neighbours, or a line for the product pairs behind it.</span>`;
      c.querySelectorAll('.bn').forEach(k => { const f = () => { st.sel = st.sel === k.dataset.n ? null : k.dataset.n; st.edge = null; draw() }; k.onclick = f; k.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); f() } } });
      c.querySelectorAll('.eh').forEach(k => k.onclick = () => { st.edge = E[+k.dataset.i]; draw() });
      detail(E, adj);
    }
    function pairTable(ps) { return `<div class="scroll"><table class="stack"><thead><tr><th>Product</th><th>Product</th><th>Category</th><th class="n">Shared</th></tr></thead><tbody>${ps.map(p => `<tr><td>${esc(p[0])}</td><td>${esc(p[1])}</td><td>${esc(p[2])}</td><td class="n">${Math.round(p[3] * 100)}%</td></tr>`).join('')}</tbody></table></div>` }
    function detail(E, adj) {
      const d = $('#bxd', el);
      if (st.edge) { const e = st.edge; d.innerHTML = `<div class="qcard"><h3>${esc(e.u)} and ${esc(e.v)}</h3><p class="note">${e.ps.length} product pair${e.ps.length > 1 ? 's' : ''} in the same category with at least ${Math.round(st.minJ * 100)}% of disclosed ingredients in common. Left column: ${esc(e.u < e.v ? e.u : e.v)}.</p>${pairTable(e.ps)}<p class="note">Search either product in 02 The Dupe Economy to compare the full lists.</p></div>`; return }
      if (!st.sel) { d.innerHTML = ''; return }
      const n = N[st.sel], o = owner(n), L = (adj[st.sel] || []).sort((a, b) => b.ps.length - a.ps.length);
      d.innerHTML = `<div class="qcard"><h3>${esc(n.name)}</h3><p class="note">${L.length} linked brands at these settings · ${n.sample_products} products in the sample · ${n.links_per_10} links per 10 products (all links) · ${esc(o.label)}</p>` +
        (L.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Linked brand</th><th class="n">Pairs</th><th>Example pair</th><th></th></tr></thead><tbody>${L.map((e, i) => { const other = e.u === st.sel ? e.v : e.u; return `<tr><td>${esc(other)}</td><td class="n">${e.ps.length}</td><td class="note">${esc(e.ps[0][0])} / ${esc(e.ps[0][1])} (${Math.round(e.ps[0][3] * 100)}%)</td><td><button class="lnk" data-k="${i}">All pairs</button></td></tr>` }).join('')}</tbody></table></div>` : '<div class="empty">No links at these settings.</div>') + '</div>';
      d.querySelectorAll('.lnk').forEach(b => b.onclick = () => { st.edge = L[+b.dataset.k]; draw() });
    }
    function table() {
      const rows = [...B.nodes].sort((a, b) => b.degree - a.degree);
      $('#bxt', el).innerHTML = `<thead><tr><th>Brand</th><th class="n">Linked brands</th><th class="n">Pairs</th><th class="n">Products in sample</th><th class="n">Links per 10 products</th><th>Owner status (March 2023)</th></tr></thead><tbody>${rows.map(n => `<tr><td>${esc(n.name)}</td><td class="n">${n.degree}</td><td class="n">${n.pairs}</td><td class="n">${n.sample_products}</td><td class="n">${n.links_per_10}</td><td>${esc(owner(n).label)}</td></tr>`).join('')}</tbody>`;
    }
    $('#bxq', el).onchange = e => { if (N[e.target.value]) { st.sel = e.target.value; st.edge = null; draw() } };
    $('#bxp', el).oninput = e => { st.minPairs = +e.target.value; $('#bxpv', el).textContent = st.minPairs; st.edge = null; draw() };
    $('#bxj', el).oninput = e => { st.minJ = +e.target.value; $('#bxjv', el).textContent = Math.round(st.minJ * 100) + '%'; st.edge = null; draw() };
    $('#bxo', el).onchange = e => { st.own = e.target.checked; draw() };
    table(); draw(); addEventListener('resize', draw);
    new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  });

  /* ---------- product view ---------- */
  lazy($('#px'), async () => {
    const el = $('#px'), D = await data(), cats = Object.keys(D.products).sort();
    const st = { cat: cats.find(c => D.products[c].stable) || cats[0], sel: null, q: '' };
    el.innerHTML = `<div class="ctl"><label>Category<select id="pxc">${cats.map(c => `<option ${c === st.cat ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select></label>
<label>Find a product in this category<input id="pxq" type="search" autocomplete="off" placeholder="brand or product name"></label></div>
<div id="pxs"></div><div class="chart" id="pxg"></div><div id="pxd" aria-live="polite"></div>`;
    function draw() {
      const G = D.products[st.cat], c = $('#pxg', el), W = c.clientWidth || 900, H = Math.min(620, Math.max(360, W * .6)), p = 16, pal = PAL[dark() ? 'dark' : 'light'];
      const X = n => p + n.x * (W - 2 * p), Y = n => p + n.y * (H - 2 * p), q = st.q.toLowerCase();
      $('#pxs', el).innerHTML = `<p class="${G.stable ? '' : 'empty'}"><b>${G.stable ? 'Stable' : 'Not stable'}:</b> run-to-run agreement (ARI) ${G.ari} against a bar of 0.8 set in advance. ${G.stable ? 'Colours show the communities from one run (seed 0).' : 'Communities change between runs, so none are drawn; links are still real nearest-neighbour links.'} ${G.nodes.length} products, each linked to its 10 closest in the category.</p>`;
      const nb = new Set(); if (st.sel != null) G.edges.forEach(e => { if (e[0] === st.sel) nb.add(e[1]); if (e[1] === st.sel) nb.add(e[0]) });
      let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Products in ${esc(st.cat)} linked to their nearest neighbours by ingredients">`;
      G.edges.forEach(e => { const on = st.sel == null || e[0] === st.sel || e[1] === st.sel; s += `<line x1="${X(G.nodes[e[0]])}" y1="${Y(G.nodes[e[0]])}" x2="${X(G.nodes[e[1]])}" y2="${Y(G.nodes[e[1]])}" stroke="${on && st.sel != null ? css('--ink') : css('--chrome')}" stroke-opacity="${on ? (st.sel == null ? .45 : 1) : .06}" stroke-width="${st.sel != null && on ? 1.6 : 1}"/>` });
      const cnt = {}; G.nodes.forEach(n => cnt[n.c] = (cnt[n.c] || 0) + 1); const comm = G.stable ? Object.keys(cnt).map(Number).sort((a, b) => cnt[b] - cnt[a]) : [];
      G.nodes.forEach((n, i) => { const hit = q && (n.b + ' ' + n.n).toLowerCase().includes(q), on = st.sel == null || i === st.sel || nb.has(i);
        const ci = comm.indexOf(n.c), fill = G.stable ? (ci < 4 ? pal[ci] : css('--chrome')) : css('--pink');
        s += `<circle class="pn" data-i="${i}" tabindex="0" role="button" aria-label="${esc(n.b)} ${esc(n.n)}" cx="${X(n)}" cy="${Y(n)}" r="${hit || i === st.sel ? 7 : 4.5}" fill="${fill}" stroke="${hit || i === st.sel ? css('--ink') : css('--bg')}" stroke-width="${hit || i === st.sel ? 2.5 : 1.5}" opacity="${on ? 1 : .15}"><title>${esc(n.b)} · ${esc(n.n)}</title></circle>` });
      c.innerHTML = s + '</svg>' + (G.stable ? `<div class="key">${comm.slice(0, 4).map((k, i) => `<span><i style="width:11px;height:11px;border-radius:50%;background:${pal[i]}"></i>Community ${i + 1} (${G.nodes.filter(n => n.c === k).length})</span>`).join('')}${comm.length > 4 ? `<span><i style="width:11px;height:11px;border-radius:50%;background:var(--chrome)"></i>${comm.length - 4} smaller ${comm.length - 4 > 1 ? 'communities' : 'community'}</span>` : ''}</div>` : '');
      c.querySelectorAll('.pn').forEach(k => { const f = () => { const i = +k.dataset.i; st.sel = st.sel === i ? null : i; draw() }; k.onclick = f; k.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); f() } } });
      const d = $('#pxd', el);
      if (st.sel == null) { d.innerHTML = q ? `<p class="note">${G.nodes.filter(n => (n.b + ' ' + n.n).toLowerCase().includes(q)).length} products match; they are drawn larger.</p>` : ''; return }
      const a = G.nodes[st.sel], L = G.edges.filter(e => e[0] === st.sel || e[1] === st.sel).map(e => [e[0] === st.sel ? e[1] : e[0], e[2]]).sort((x, y) => y[1] - x[1]);
      d.innerHTML = `<div class="qcard"><h3>${esc(a.b)} · ${esc(a.n)}</h3><div class="scroll"><table class="stack"><thead><tr><th>Linked product</th><th class="n">Shared (Jaccard)</th><th>Same community</th></tr></thead><tbody>${L.map(([j, w]) => `<tr><td><b>${esc(G.nodes[j].b)}</b> ${esc(G.nodes[j].n)}</td><td class="n">${Math.round(w * 100)}%</td><td>${G.stable ? (G.nodes[j].c === a.c ? 'yes' : 'no') : '<span class="note">n/a</span>'}</td></tr>`).join('')}</tbody></table></div><p class="note">Includes same-brand neighbours. Open 02 The Dupe Economy to compare full lists and prices.</p></div>`;
    }
    $('#pxc', el).onchange = e => { st.cat = e.target.value; st.sel = null; draw() };
    $('#pxq', el).oninput = e => { st.q = e.target.value.trim(); draw() };
    draw(); addEventListener('resize', draw);
    new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  });
})();
