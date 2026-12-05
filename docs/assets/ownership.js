/* Gloss Margin 04: ownership explorer and "Who Owns Your Makeup Bag?". Data: docs/data/ownership.json. */
(() => {
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  // status colours: owned = accent, licence = tint, others neutral; each bucket also carries a text label
  const COL = { own: 'var(--pink)', lic: '#F5B8CB', min: '#7E1734', typ: 'var(--mute)', oth: 'var(--line)', unr: 'var(--chrome)' };
  fetch('data/ownership.json').then(r => r.json()).then(D => {
    const NAME = Object.fromEntries(D.buckets), B = Object.fromEntries(D.brands.map(b => [b.n, b]));
    $('#obar').innerHTML = D.buckets.filter(([k]) => D.share[k] > 0).map(([k, t]) => `<span style="width:${D.share[k] * 100}%;background:${COL[k]}" title="${esc(t)}: ${(D.share[k] * 100).toFixed(1)}%"></span>`).join('');
    $('#okey').innerHTML = D.buckets.map(([k, t]) => `<span><i style="width:11px;height:11px;border-radius:3px;background:${COL[k]}"></i>${esc(t)} ${(D.share[k] * 100).toFixed(1)}%</span>`).join('');

    /* makeup bag */
    const bag = [];
    const mb = $('#mb');
    mb.innerHTML = `<div class="ctl"><label>Search a product or brand<input id="mbq" type="search" autocomplete="off" placeholder="e.g. Fenty, Laguna, mascara"></label></div>
<ul id="mbr" class="results" role="listbox" aria-label="Matching products"></ul><div id="mbo" aria-live="polite"></div>`;
    const q = $('#mbq'), res = $('#mbr');
    q.oninput = () => {
      const t = q.value.trim().toLowerCase(); if (t.length < 2) { res.innerHTML = ''; return }
      const brands = D.brands.filter(b => b.n.toLowerCase().includes(t)).slice(0, 5).map(b => ['brand', b.n, `whole brand · ${b.l} listings`]);
      const prods = D.products.filter(p => (p[0] + ' ' + p[1]).toLowerCase().includes(t)).slice(0, 25).map(p => ['product', p[0], p[1]]);
      const hits = [...brands, ...prods];
      res.innerHTML = hits.length ? hits.map((h, i) => `<li><button data-i="${i}"><b>${esc(h[1])}</b> ${esc(h[2])}</button></li>`).join('') : '<li class="note">Nothing matches. Brands sold elsewhere are not in the Sephora data.</li>';
      res.querySelectorAll('button').forEach(b => b.onclick = () => { const h = hits[+b.dataset.i]; bag.push({ brand: h[1], label: h[0] === 'brand' ? h[1] : h[2] }); q.value = ''; res.innerHTML = ''; draw(); q.focus() });
    };
    function draw() {
      const o = $('#mbo');
      if (!bag.length) { o.innerHTML = '<p class="note">Your bag is empty. Add a few items to see who stands behind them.</p>'; return }
      const by = {};
      bag.forEach((x, i) => { const b = B[x.brand] || { b: 'unr' }; const key = b.b === 'own' || b.b === 'lic' || b.b === 'typ' ? b.g + '|' + b.b : b.b; (by[key] = by[key] || []).push([x, i, b]) });
      const order = Object.keys(by).sort((a, b) => by[b].length - by[a].length);
      o.innerHTML = order.map(k => { const [g, s] = k.includes('|') ? k.split('|') : [null, k];
        const head = s === 'own' ? `Owned or controlled by ${esc(g)}` : s === 'lic' ? `Made under licence by ${esc(g)} (brand not owned)` : s === 'typ' ? `In ${esc(g)}'s reporting; type of tie not disclosed` : esc(NAME[s]);
        return `<div class="qcard" style="border-left-color:${COL[s]}"><h3>${head} <span class="note">(${by[k].length})</span></h3><ul class="bag">${by[k].map(([x, i, b]) => `<li>${esc(x.label)}${x.label !== x.brand ? ` <span class="note">${esc(x.brand)}</span>` : ''}<button class="lnk" data-r="${i}" aria-label="Remove ${esc(x.label)}">Remove</button></li>`).join('')}</ul></div>` }).join('') +
        `<p class="note">"Not verified" means no official source was found for March 2023; the brand may be independent or owned by a group that does not name it. Ownership can change after 2023.</p>`;
      o.querySelectorAll('button[data-r]').forEach(b => b.onclick = () => { bag.splice(+b.dataset.r, 1); draw() });
    }
    draw();

    /* brand explorer */
    const ox = $('#ox'); let open = null;
    ox.innerHTML = `<div class="ctl"><label>Brand or group<input id="oxq" type="search" placeholder="e.g. L'Oréal, Tarte" autocomplete="off"></label><label>Status<select id="oxs"><option value="">All statuses</option>${D.buckets.map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}</select></label></div><p class="note" id="oxc"></p><div class="scroll"><table class="stack" id="oxt"></table></div>`;
    const go = () => {
      const t = $('#oxq').value.trim().toLowerCase(), s = $('#oxs').value;
      const R = D.brands.filter(b => (!s || b.b === s) && (!t || b.n.toLowerCase().includes(t) || (b.g || '').toLowerCase().includes(t)));
      $('#oxc').textContent = `${R.length} of ${D.brands.length} brands; ${R.reduce((a, b) => a + b.l, 0).toLocaleString()} listings.`;
      $('#oxt').innerHTML = `<thead><tr><th>Brand</th><th>Operating group</th><th>Status</th><th>Evidence</th><th class="n">Listings</th><th></th></tr></thead><tbody>${R.slice(0, 120).map(b => `<tr><td>${esc(b.n)}</td><td>${esc(b.g) || '<span class="note">none verified</span>'}</td><td><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${COL[b.b]};margin-right:6px"></span>${esc(NAME[b.b])}</td><td>${b.e === 'V1' ? 'Filing near March 2023' : b.e === 'V2' ? 'Official announcement' : '<span class="note">none found</span>'}</td><td class="n">${b.l}</td><td>${b.s.length || b.q ? `<button class="lnk" data-n="${esc(b.n)}" aria-expanded="${open === b.n}">Evidence</button>` : ''}</td></tr>` + (open === b.n ? `<tr class="cmp"><td colspan="6">${b.q ? `<p>"${esc(b.q)}"</p>` : ''}${b.note ? `<p class="note">${esc(b.note)}</p>` : ''}<p class="note">${esc(b.v)}${b.pct != null ? ` · stake ${b.pct}%` : ''}</p>${b.s.map(s => `<a href="${esc(s[1])}">${esc(s[0])}</a>`).join('<br>')}</td></tr>` : '')).join('')}</tbody>`;
      ox.querySelectorAll('button[data-n]').forEach(x => x.onclick = () => { open = open === x.dataset.n ? null : x.dataset.n; go() });
    };
    $('#oxq').oninput = go; $('#oxs').onchange = go; go();
  }).catch(e => { $('#mb').innerHTML = `<p class="note">Could not load data (${esc(e.message)}).</p>` });
})();
