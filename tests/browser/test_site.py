"""Browser tests for the site in docs/. Needs: pip install playwright && python -m playwright install chromium.
Checks every page at desktop and mobile width, in light and dark: no script errors, no sideways scroll,
readable text contrast, and that the main interactive controls work with mouse and keyboard."""
from __future__ import annotations

import functools
import http.server
import threading
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
DOCS = Path(__file__).resolve().parents[2] / "docs"
PAGES = ["index.html", "dupe-economy.html", "beauty-network.html", "ownership.html", "price-architect.html",
         "buying-the-brand.html", "behind-the-gloss.html", "receipts.html", "fine-print.html"]
IGNORE = ("fonts.googleapis", "fonts.gstatic", "ERR_TUNNEL", "ERR_NAME_NOT_RESOLVED", "net::ERR")

CONTRAST_JS = """() => {
 const lum = c => { const m = c.match(/[\\d.]+/g).slice(0,3).map(Number).map(v => { v/=255; return v<=0.03928? v/12.92 : Math.pow((v+0.055)/1.055,2.4) }); return 0.2126*m[0]+0.7152*m[1]+0.0722*m[2] };
 const bgOf = el => { while (el) { const b = getComputedStyle(el).backgroundColor; if (b && !/rgba\\(.*,\\s*0\\)$/.test(b) && b !== 'transparent') return b; el = el.parentElement } return getComputedStyle(document.body).backgroundColor };
 const bad = [];
 for (const el of document.querySelectorAll('p, td, th, li, label, h1, h2, h3, a, button')) {
   if (!el.offsetParent || !el.textContent.trim()) continue;
   const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || +cs.opacity < 0.5) continue;
   const a = lum(cs.color), b = lum(bgOf(el)), r = (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
   const big = parseFloat(cs.fontSize) >= 18.5 || (parseFloat(cs.fontSize) >= 14 && +cs.fontWeight >= 700);
   if (r < (big ? 3 : 4.5)) bad.push([el.tagName, el.textContent.trim().slice(0,40), r.toFixed(2)]);
 }
 return bad.slice(0, 10);
}"""


@pytest.fixture(scope="session")
def base_url():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="session")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def open_page(browser, url, width=1280, theme="light"):
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    ctx.add_init_script(f"try{{localStorage.setItem('gm-theme','{theme}')}}catch(e){{}}")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" and not any(s in m.text for s in IGNORE) else None)
    page.goto(url)
    page.wait_for_load_state("networkidle")
    # scroll through so lazy explorers load
    page.evaluate("async () => { for (let y = 0; y < document.body.scrollHeight; y += 700) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)) } }")
    page.wait_for_timeout(600)
    return ctx, page, errors


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1280, 390])
@pytest.mark.parametrize("name", PAGES)
def test_page_loads_clean(browser, base_url, name, width, theme):
    ctx, page, errors = open_page(browser, f"{base_url}/{name}", width, theme)
    try:
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1, "page scrolls sideways"
        assert page.evaluate("document.documentElement.dataset.theme") == theme
        assert page.locator("h1").count() == 1
        bad = page.evaluate(CONTRAST_JS)
        assert not bad, f"low contrast: {bad}"
    finally:
        ctx.close()


def test_dupe_explorer(browser, base_url):
    ctx, page, errors = open_page(browser, f"{base_url}/dupe-economy.html#p=P445424")
    try:
        page.wait_for_selector("#dxo table")
        assert "Urban Decay" in page.locator("#dxo .qcard").inner_text()
        page.fill("#dxs", "0.95"); page.dispatch_event("#dxs", "input")
        assert "No suitable match" in page.locator("#dxo").inner_text() or page.locator("#dxo tbody tr").count() >= 1
        page.fill("#dxs", "0.5"); page.dispatch_event("#dxs", "input")
        page.locator("#dxo button.lnk").first.click()
        assert "In both" in page.locator("#dxo").inner_text()
        page.fill("#dxq", "nars"); page.locator("#dxr button").first.focus(); page.keyboard.press("Enter")
        assert "NARS" in page.locator("#dxo .qcard").inner_text()
        page.fill("#txs", "4"); page.dispatch_event("#txs", "input")
        assert "25%" in page.locator("#txv").inner_text()
        page.fill("#ixq", "aqua")
        assert page.locator("#ixo tbody tr").count() >= 1
        assert not errors, errors
    finally:
        ctx.close()


def test_network_explorer(browser, base_url):
    ctx, page, errors = open_page(browser, f"{base_url}/beauty-network.html")
    try:
        page.locator("#bxc circle.bn").first.focus(); page.keyboard.press("Enter")
        assert page.locator("#bxd .qcard").count() == 1
        page.locator("#bxd button.lnk").first.click()
        assert page.locator("#bxd tbody tr").count() >= 1
        page.check("#bxo")
        assert "Licence" in page.locator("#bxk").inner_text()
        page.select_option("#pxc", "Face Serums")
        assert "Not stable" in page.locator("#pxs").inner_text()
        assert not errors, errors
    finally:
        ctx.close()


def test_price_lab_and_ownership(browser, base_url):
    ctx, page, errors = open_page(browser, f"{base_url}/price-architect.html")
    try:
        page.select_option("#sxt", "celebrity")
        assert page.locator("#sxtab tbody tr").count() == 7
        page.locator("#bm .seg input[value=anti_aging]").check()
        assert "$" in page.locator("#bmo").inner_text()
    finally:
        ctx.close()
    ctx, page, errors = open_page(browser, f"{base_url}/ownership.html")
    try:
        page.fill("#mbq", "clinique"); page.locator("#mbr button").first.click()
        assert "Estée Lauder" in page.locator("#mbo").inner_text()
        assert not errors, errors
    finally:
        ctx.close()


def test_buying_the_brand(browser, base_url):
    ctx, page, errors = open_page(browser, f"{base_url}/buying-the-brand.html")
    try:
        page.select_option("#pd", "kylie")
        assert "79.8%" in page.locator("#pt").inner_text()
        page.select_option("#pb", "paid")
        assert "108.2%" in page.locator("#pt").inner_text()
        assert page.locator("#cf tbody tr").count() >= 15
        assert "7.1%" in page.locator("#rev").inner_text()
        page.fill("#fh", "0"); page.dispatch_event("#fh", "input")
        assert "0%" in page.locator("#fo").inner_text()
        assert not errors, errors
    finally:
        ctx.close()
