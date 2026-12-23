#!/usr/bin/env python3
"""
NeuralSeek brand renderer. Turns a filled template into final PNG / PDF files and checks it.

  pip install playwright && python -m playwright install chromium
  python render.py templates/social-post.html                       # PNG per frame
  python render.py templates/social-post.html --content my.json     # fill slots from JSON, then render
  python render.py templates/deck.html --pdf                        # one PDF, one page per frame
  python render.py templates/one-pager.html                         # PDF (template asks for it)

content.json (all keys optional):
  {
    "_palette": "night", "_texture": "silk", "_layout": "product",   # applied to every frame
    "headline": "Governed AI, <span class=\"kp\">in production</span>",
    "sub": "...", "eyebrow": "...", "cta": "...",
    "screenshot": "../../Product Screenshots/maistro-editor/flow_seek.png",
    "frames": [ { "headline": "...", "_palette": "dawn" }, ... ]           # per-frame values, in order
  }

The script exits with code 1 if a QA check fails (fonts missing, text over its line limit,
text overlapping the logo/screenshot, text outside the safe margin). Fix the copy, not the layout.
"""
import argparse, json, pathlib, re, sys
from playwright.sync_api import sync_playwright

FILL_JS = """
(c) => {
  const setFrame = (f, data) => {
    for (const [k, v] of Object.entries(data || {})) {
      if (k === 'frames') continue;
      if (k.startsWith('_')) { f.setAttribute('data-' + k.slice(1), v); continue; }
      f.querySelectorAll('[data-slot="' + k + '"]').forEach(el => {
        if (el.tagName === 'IMG') el.src = v; else if (el.querySelector('img') && k === 'screenshot') el.querySelector('img').src = v; else el.innerHTML = v;
      });
    }
  };
  const frames = [...document.querySelectorAll('.frame')];
  frames.forEach(f => setFrame(f, c));
  (c.frames || []).forEach((d, i) => frames[i] && setFrame(frames[i], d));
}
"""

QA_JS = """
() => {
  const issues = [];
  const fams = ['600 40px Sora', '400 20px "Albert Sans"', '500 20px "JetBrains Mono"'];
  fams.forEach(f => { if (!document.fonts.check(f)) issues.push('Font not loaded: ' + f); });
  const frames = [...document.querySelectorAll('.frame')];
  frames.forEach((fr, i) => {
    const n = 'frame ' + (i + 1);
    const R = fr.getBoundingClientRect();
    const text = [...fr.querySelectorAll('[data-slot]')].filter(e => e.tagName !== 'IMG' && !e.classList.contains('window') && e.offsetParent !== null && e.textContent.trim());
    const blocks = [...fr.querySelectorAll('.logo:not(.glass .logo), .window, .lockup')].filter(e => e.offsetParent !== null);
    text.forEach(e => {
      const r = e.getBoundingClientRect();
      const lh = parseFloat(getComputedStyle(e).lineHeight);
      const max = parseInt(e.dataset.maxLines || '0');
      if (max && lh) { const lines = Math.round(r.height / lh); if (lines > max) issues.push(`${n}: "${e.dataset.slot}" has ${lines} lines (max ${max}). Shorten the copy.`); }
      if (r.right > R.right - 40 || r.bottom > R.bottom - 40 || r.left < R.left + 30 || r.top < R.top + 30) issues.push(`${n}: "${e.dataset.slot}" goes outside the safe margin.`);
      if (e.scrollWidth > e.clientWidth + 2) issues.push(`${n}: "${e.dataset.slot}" overflows horizontally.`);
      blocks.forEach(b => {
        if (b.contains(e) || e.contains(b)) return;
        const q = b.getBoundingClientRect();
        if (r.left < q.right && r.right > q.left && r.top < q.bottom && r.bottom > q.top) issues.push(`${n}: "${e.dataset.slot}" overlaps ${b.className.split(' ')[0]}.`);
      });
    });
    const st = getComputedStyle(fr).backgroundImage;
    if (!fr.classList.contains('transparent') && !['flat-dark','flat-light','white'].includes(fr.dataset.palette) && (!st || st === 'none'))
      issues.push(`${n}: no texture for palette="${fr.dataset.palette}" texture="${fr.dataset.texture}" in this format (check allowed palettes).`);
  });

  // Extra checks for every visible text, not only data-slot (added 2026-12-21)
  frames.forEach((fr, i) => {
    const n = 'frame ' + (i + 1);
    const R = fr.getBoundingClientRect();
    const logo = fr.querySelector('.logo:not(.glass .logo)');
    const L = logo ? logo.getBoundingClientRect() : null;
    fr.querySelectorAll('*').forEach(e => {
      if (e.closest('.window,.logo,.foot,.eyebrow,small,.grid,.bound-label,.k,.dw,.dgrp')) return;
      const own = [...e.childNodes].filter(c => c.nodeType === 3 && c.textContent.trim()).map(c => c.textContent).join('');
      if (!own.trim()) return;
      const cs = getComputedStyle(e), fs = parseFloat(cs.fontSize), r = e.getBoundingClientRect();
      if (fs < 24) issues.push(`${n}: text "${own.trim().slice(0, 30)}" is ${fs}px (min 24px).`);
      if (r.right > R.right - 40 || r.bottom > R.bottom - 40) issues.push(`${n}: text "${own.trim().slice(0, 30)}" goes outside the safe margin.`);
      if (L && r.left < L.right && r.right > L.left && r.top < L.bottom && r.bottom > L.top) issues.push(`${n}: text "${own.trim().slice(0, 30)}" overlaps the logo.`);
    });
    fr.querySelectorAll('ul.body').forEach(u => { if (u.children.length > 4) issues.push(`${n}: ${u.children.length} bullets (max 4).`); });
  });
    if (document.querySelector('meta[name=ns-template][content=deck]')) frames.forEach((f, i) => { if (f.dataset.texture === 'streak') issues.push(`frame ${i + 1}: texture "streak" is not allowed in decks (use silk or ribbon).`); });
  // Canvas and image legibility (added 2026-12-21)
  frames.forEach((fr, i) => {
    const n = 'frame ' + (i + 1);
    fr.querySelectorAll('.window img, .dn.ui img').forEach(im => {
      if (!im.naturalWidth) { issues.push(`${n}: image did not load (${im.getAttribute('src')}).`); return; }
      const r = im.getBoundingClientRect(), sc = r.width / im.naturalWidth;
      if (sc > 1.05) issues.push(`${n}: image is upscaled ${sc.toFixed(2)}x (blurry). Use the original capture or a crop at 2x or more.`);
      if (fr.classList.contains('s-canvas') && (r.width < 1100 || r.height < 330)) issues.push(`${n}: canvas shown at ${Math.round(r.width)}x${Math.round(r.height)} px (min 1100x330). Use a wider capture or split it into a left and a right half.`);
      if (fr.dataset.palette === 'dawn' && /canvas|shot|nodes|tall|diagram/.test(fr.className)) issues.push(`${n}: canvas, tall, screenshots and node crops go on Night, not Dawn.`);
    });
  });
  // Deck rhythm: Night default, Dawn only as a break (added 2026-12-21)
  if (document.querySelector('meta[name=ns-template][content=deck]')) {
    const pal = frames.map(f => f.dataset.palette);
    pal.forEach((p, i) => { if (!['night', 'dawn'].includes(p)) issues.push(`frame ${i + 1}: palette "${p}" not allowed in decks (night or dawn).`); });
    if (pal.length > 1 && (pal[0] !== 'night' || pal[pal.length - 1] !== 'night')) issues.push('deck: first and last slide must be Night.');
    for (let i = 2; i < pal.length; i++) if (pal[i] === 'dawn' && pal[i - 1] === 'dawn' && pal[i - 2] === 'dawn') issues.push(`deck: 3 Dawn slides in a row at frame ${i + 1} (max 2).`);
    const dawn = pal.filter(p => p === 'dawn').length;
    if (pal.length >= 6 && dawn / pal.length > 0.4) issues.push(`deck: ${Math.round(100 * dawn / pal.length)}% Dawn slides (max 40%, target about 30%).`);
  }
  // Structure limits per layout (added 2026-12-21, v3)
  frames.forEach((fr, i) => {
    const n = 'frame ' + (i + 1);
    if (fr.classList.contains('s-flow')) {
      const tiers = fr.querySelectorAll('.tiers > .steps');
      const row = fr.querySelectorAll('.steps > .step, .steps > .grp > .step');
      if (!tiers.length && row.length > 5) issues.push(`${n}: flow has ${row.length} steps in one row (max 5). Use two tiers (.tiers, up to 8 steps).`);
      if (tiers.length > 2) issues.push(`${n}: flow has ${tiers.length} tiers (max 2).`);
      if (tiers.length) {
        if (fr.querySelectorAll('.tiers .step').length > 8) issues.push(`${n}: flow has more than 8 steps. Ask the brand owner.`);
        tiers.forEach(u => { const cols = [...u.children].reduce((a, c) => a + (c.classList.contains('grp') ? 2 : 1), 0); if (cols > 4) issues.push(`${n}: a flow tier has ${cols} columns (max 4).`); });
      }
    }
    if (fr.classList.contains('s-nodes') && fr.querySelectorAll('.rows > .row').length > 6) issues.push(`${n}: nodes has more than 6 rows. Split by node group only if the source page does.`);
    if (fr.classList.contains('s-rows') && fr.querySelectorAll('.table > .tr').length > (fr.querySelector('.ask') ? 6 : 8)) issues.push(`${n}: rows has too many rows (max 8, or 6 with an .ask line).`);
    if (fr.querySelectorAll('.notes > .nb').length > 3) issues.push(`${n}: notes has more than 3 blocks.`);
    if (fr.querySelector('.notes') && !fr.classList.contains('has-note')) issues.push(`${n}: slide has .notes but not the has-note class.`);
    if (fr.querySelector('.notes') && !/s-(flow|diagram|nodes|canvas|rows)/.test(fr.className)) issues.push(`${n}: notes only go on flow, diagram, nodes, canvas or rows slides.`);
    if (fr.classList.contains('s-tall') && fr.querySelectorAll('.groups > .g').length > 5) issues.push(`${n}: tall has more than 5 text groups (max 5). See START_HERE 3b for the two-slide rule.`);
    fr.querySelectorAll('.s-canvas .window img, .s-tall .window img').forEach(im => {
      if (!im.naturalWidth) return;
      const a = im.naturalWidth / im.naturalHeight;
      if (fr.classList.contains('s-canvas') && a < 2.2) issues.push(`${n}: capture is ${a.toFixed(2)}:1; a canvas slide needs 2.2:1 or wider. Use a tall slide.`);
      if (fr.classList.contains('s-tall') && a >= 2.2) issues.push(`${n}: capture is ${a.toFixed(2)}:1 (wide). Use a canvas slide, it fills the full width.`);
    });
    // Diagrams and node crops (added 2026-12-23)
    if (fr.classList.contains('s-diagram')) {
      if (!fr.querySelector('.dg')) issues.push(`${n}: diagram slide without a .dg block.`);
      if (fr.querySelectorAll('.dn').length > 10) issues.push(`${n}: diagram has more than 10 nodes. Ask the brand owner.`);
      if (fr.querySelectorAll('.dn.hl').length > 1) issues.push(`${n}: diagram has more than one highlighted node.`);
    }
    if (fr.classList.contains('s-nodes')) fr.querySelectorAll('.row .window img').forEach(im => {
      if (!im.naturalWidth) return;
      const src = im.getAttribute('src'), a = im.naturalWidth / im.naturalHeight;
      if (a < 3 || a > 12) issues.push(`${n}: node crop ${src} is ${a.toFixed(1)}:1. Crop the node alone, edge to edge (crop_ui.py).`);
    });
    // Notes never touch the content above them
    const nt = fr.querySelector('.notes');
    if (nt) { const top = nt.getBoundingClientRect().top; fr.querySelectorAll('.step,.row,.tr,.dn,.window img').forEach(e => { if (e.getBoundingClientRect().bottom > top + 1) issues.push(`${n}: content runs into the notes.`); }); }
  });
  // Deck script (tokens/deck.js): diagrams, wires, labels
  if (document.querySelector('meta[name=ns-template][content=deck]')) {
    if (!window.__nsDeck) issues.push('deck: tokens/deck.js did not run. Keep the <script> line of the template and its relative path.');
    else issues.push(...window.__nsDeck.issues);
  }
  return [...new Set(issues)];
}
"""

CONTRAST_JS = """
() => [...document.querySelectorAll('.frame')].map((fr, i) => {
  const R = fr.getBoundingClientRect();
  const items = [...fr.querySelectorAll('small, .s-flow .cap, .s-flow .bound-label, .s-diagram .dn p, .s-diagram .dw, .s-diagram .dgrp')].filter(e => e.offsetParent !== null && e.textContent.trim()).map(e => {
    const r = e.getBoundingClientRect(), c = getComputedStyle(e).color.match(/[\\d.]+/g).map(Number);
    return { text: e.textContent.trim().slice(0, 24), x: r.left - R.left, y: r.top - R.top, w: r.width, h: r.height, rgb: c.slice(0, 3), a: c.length > 3 ? c[3] : 1 };
  });
  return { i, items };
}).filter(f => f.items.length)
"""


def contrast_issues(pg, min_ratio=4.5):
    """Small texts (step numbers, edge labels, captions) must keep 4.5:1 over the real pixels behind them, texture included."""
    try:
        import io
        import numpy as np
        from PIL import Image
    except ImportError:
        print("QA: contrast check skipped (pip install pillow numpy)")
        return []
    out = []
    data = pg.evaluate(CONTRAST_JS)
    if not data:
        return out
    frames = pg.query_selector_all(".frame")
    pg.add_style_tag(content=".frame *{color:transparent!important;text-shadow:none!important;-webkit-text-fill-color:transparent!important}")
    pg.wait_for_timeout(100)
    lum = lambda a: (lambda c: 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2])(np.where(a <= 0.03928, a / 12.92, ((a + 0.055) / 1.055) ** 2.4))
    for fdata in data:
        img = np.asarray(Image.open(io.BytesIO(frames[fdata["i"]].screenshot())).convert("RGB")).astype(float) / 255
        for it in fdata["items"]:
            x0, y0 = max(int(it["x"]), 0), max(int(it["y"]), 0)
            reg = img[y0:int(it["y"] + it["h"]) + 1, x0:int(it["x"] + it["w"]) + 1]
            if reg.size == 0:
                continue
            fg = np.array(it["rgb"]) / 255
            eff = it["a"] * fg + (1 - it["a"]) * reg  # text color blended over each background pixel
            l1, l2 = lum(eff), lum(reg)
            ratio = (np.maximum(l1, l2) + .05) / (np.minimum(l1, l2) + .05)
            worst = float(np.percentile(ratio, 2))
            if worst < min_ratio:
                out.append(f"frame {fdata['i'] + 1}: \"{it['text']}\" has contrast {worst:.1f}:1 over the texture (min {min_ratio}:1). Use a stronger scrim/backing; do not change the copy.")
    pg.evaluate("document.querySelectorAll('style').forEach(s => { if (s.textContent.includes('color:transparent!important')) s.remove(); })")
    return out


def locked_issues(src):
    """Decks: the layout is locked. No style= attributes, no extra CSS, same <style> block as templates/deck.html."""
    html = src.read_text(encoding="utf-8")
    if 'name="ns-template" content="deck"' not in html:
        return []
    out = []
    frames = re.findall(r'<section\s[^>]*class="frame.*?</section>', html, re.S)
    for i, f in enumerate(frames, 1):
        for st in re.findall(r"<[^>]*\sstyle\s*=\s*[\"']([^>]*?)[\"'][\s>]", f):
            out.append(f"frame {i}: inline style '{st}' is not allowed (locked layout). Remove it; use check_deck.py --fix for title sizes.")
    css = lambda h: ["".join(c.split()) for c in re.findall(r"<style[^>]*>(.*?)</style>", h, re.S)]
    ref = pathlib.Path(__file__).resolve().parent / "templates" / "deck.html"
    if ref.exists() and css(html) != css(ref.read_text(encoding="utf-8")):
        out.append("deck: the <style> block is not the one in templates/deck.html (edited, extra CSS or an old template). Copy the current block; never edit it.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--content")
    ap.add_argument("--out", default="out")
    ap.add_argument("--scale", type=float, default=1)
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--no-qa", action="store_true")
    a = ap.parse_args()
    src = pathlib.Path(a.html).resolve()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    content = json.loads(pathlib.Path(a.content).read_text()) if a.content else None
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2100, "height": 2200}, device_scale_factor=a.scale)
        pg.goto(src.as_uri(), wait_until="networkidle")
        if content: pg.evaluate(FILL_JS, content)
        pg.evaluate("document.fonts.ready")
        if pg.evaluate("!!document.querySelector('script[src*=\"deck.js\"]')"):
            try: pg.wait_for_function("window.__nsDeck", timeout=5000)
            except Exception: pass  # reported by the QA
        pg.wait_for_timeout(300)
        issues = [] if a.no_qa else locked_issues(src) + pg.evaluate(QA_JS)
        if not a.no_qa: issues += contrast_issues(pg)
        for s in issues: print("QA:", s)
        want_pdf = a.pdf or pg.evaluate("!!document.querySelector('meta[name=ns-output][content=pdf]')")
        frames = pg.query_selector_all(".frame")
        stem = src.stem
        if want_pdf:
            w, h = pg.evaluate("(()=>{const r=document.querySelector('.frame').getBoundingClientRect();return [r.width,r.height]})()")
            # Decks: also export a flat PDF (one image per slide). PDF viewers blend the semi-transparent
            # scrim differently (grey, dull or grainy backgrounds); a flat PDF looks the same everywhere.
            flat_pngs = []
            if frames and all(f.evaluate("e=>e.classList.contains('fmt-slide')") for f in frames):
                import tempfile
                tmp = pathlib.Path(tempfile.mkdtemp())
                for i, f in enumerate(frames, 1):
                    fp = tmp / f"s{i:03d}.png"; f.screenshot(path=str(fp)); flat_pngs.append(fp)
            pg.add_style_tag(content=f"@page{{size:{w}px {h}px;margin:0}} html,body{{background:none!important}} body.ns-doc{{display:block;padding:0}} .frame{{page-break-after:always;break-after:page}}")
            pg.emulate_media(media="print")
            path = out / (f"{stem}-text.pdf" if flat_pngs else f"{stem}.pdf")
            pg.pdf(path=str(path), width=f"{w}px", height=f"{h}px", print_background=True, prefer_css_page_size=True)
            print("PDF:", path)
            if flat_pngs:
                try:
                    import img2pdf
                    lay = img2pdf.get_layout_fun((img2pdf.px_to_pt(w, 96), img2pdf.px_to_pt(h, 96)))
                    flat = out / f"{stem}.pdf"
                    flat.write_bytes(img2pdf.convert([str(x) for x in flat_pngs], layout_fun=lay))
                    print("PDF (flat, share this one):", flat)
                except ImportError:
                    print("WARN: pip install img2pdf to get the flat PDF; share nothing from the -text.pdf if the background looks grey or grainy.")
        else:
            for i, f in enumerate(frames, 1):
                transparent = f.evaluate("e=>e.classList.contains('transparent')")
                if transparent: pg.evaluate("document.documentElement.style.background='transparent';document.body.style.background='transparent'")
                path = out / f"{stem}-{i:02d}.png"
                f.screenshot(path=str(path), omit_background=transparent)
                print("PNG:", path)
        b.close()
    if issues: sys.exit(1)

if __name__ == "__main__":
    main()
