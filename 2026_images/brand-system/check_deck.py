#!/usr/bin/env python3
"""
NeuralSeek brand: ONE command to finish and check a deck.

  python check_deck.py my-deck.html --fix --out out                         # new deck
  python check_deck.py my-deck.html --source source.pdf --fix --out out     # remake of an existing deck

--fix writes into my-deck.html the choices that must not depend on who makes the deck:
  page numbers · texture (silk) · Night / Dawn per slide · key phrase in violet (remakes) · title size · highlighted node.
Remakes also need links.txt next to the deck (see compare_links.py), and dropped.txt / allow-added.txt if used.
Runs render.py, compare_words.py and compare_links.py, and writes out/review.pdf: source page and slide side by side,
diagrams first. A person looks at review.pdf before the deck is sent. Exit code 1 if any check fails.
"""
import argparse, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
SEC = re.compile(r'<section\s[^>]*class="frame.*?</section>', re.S)
FIRST, SECOND = ("stats", "rows", "text", "content", "split"), ("flow", "diagram")
SMALL = {"a", "an", "the", "of", "to", "into", "in", "on", "at", "for", "from", "with", "by", "and", "or", "that", "than", "is", "are",
         "el", "la", "los", "las", "un", "una", "de", "del", "al", "a", "en", "con", "por", "para", "y", "o", "que", "se"}


def kind(sec):
    m = re.search(r'class="[^"]*\bs-([a-z]+)', sec)
    return "" if not m else "ui" if 'class="dn ui' in sec else m.group(1)  # a diagram with real UI stays Night


def palettes(kinds):
    """About 30% Dawn, spread out: light types first (stats, rows, text, content, split), then flow and diagram. Never two in a row unless needed, never three."""
    n, out = len(kinds), ["night"] * len(kinds)
    goal = round(n * .3)
    for gap in (1, 0):
        for group in (FIRST, SECOND):
            for i in range(1, n - 1):
                if out.count("dawn") >= goal: return out
                if kinds[i] not in group or out[i] == "dawn": continue
                near = [out[j] == "dawn" for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < n]
                if gap and (out[i - 1] == "dawn" or out[i + 1] == "dawn"): continue
                t = out[:]; t[i] = "dawn"
                if any(t[j:j + 3] == ["dawn"] * 3 for j in range(n)): continue
                out = t
    return out


def key_phrase(title):
    """After the colon; else after the last inner period; else after the last comma; else the last words, never starting with an article or preposition."""
    t = title.strip()
    for sign in (r":\s+", r"[.?!]\s+", r",\s+"):
        c = list(re.finditer(sign, t))
        if c:
            m = c[0] if sign.startswith(":") else c[-1]
            return t[m.end():]
    w = t.split(" ")
    k = max(len(w) - 2, 0)
    while k > 0 and re.sub(r"\W", "", w[k]).lower() in SMALL: k -= 1
    return " ".join(w[k:]) if k > 0 else w[-1]


def highlight(sec):
    """One highlighted node per diagram: the one with most solid arrows going out (2 or more, no tie). Never in a flow."""
    sec = re.sub(r'(class="(?:node|dn)) hl"', r'\1"', sec)
    if kind(sec) != "diagram": return sec
    n = {}
    for cls, a in re.findall(r'<i class="dw([^"]*)"[^>]*data-from="([^"]+)"', sec):
        if "dash" not in cls: n[a] = n.get(a, 0) + 1
    top = max(n.values(), default=0)
    best = [k for k, v in n.items() if v == top]
    return sec if top < 2 or len(best) > 1 else re.sub(rf'class="dn"( data-id="{re.escape(best[0])}")', r'class="dn hl"\1', sec)


def fix(path, remake):
    html = path.read_text(encoding="utf-8")
    secs = SEC.findall(html)
    pal = palettes([kind(s) for s in secs])
    it = iter(range(len(secs)))

    def one(m):
        i = next(it); s = highlight(m.group(0))
        s = re.sub(r'data-palette="[^"]*"', f'data-palette="{pal[i]}"', s, count=1)
        s = re.sub(r'data-texture="[^"]*"', 'data-texture="silk"', s, count=1)
        s = re.sub(r'(data-slot="pg">)[^<]*', rf"\g<1>{i + 1:02d}", s)

        def title(t):
            body = t.group(3); plain = re.sub(r'</?span[^>]*>', "", body)
            if "<" in plain or (not remake and 'class="kp"' in body): return t.group(0)
            plain = " ".join(plain.split()); kp = key_phrase(plain)
            return t.group(1) + plain[:len(plain) - len(kp)] + f'<span class="kp">{kp}</span>' + t.group(4)
        s = re.sub(r'(<(h[12])\b[^>]*data-slot="(?:title|headline)"[^>]*>)(.*?)(</\2>)', title, s, count=1, flags=re.S)
        return re.sub(r'(<h2 class="title"[^>]*?)\s+data-size="[^"]*"', r"\1", s, count=1)
    html = SEC.sub(one, html)
    path.write_text(html, encoding="utf-8")
    # title size, measured in the browser: slides with a diagram, table, notes or capture take a one-line title
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 2100, "height": 2200})
        pg.goto(path.resolve().as_uri(), wait_until="networkidle"); pg.evaluate("document.fonts.ready")
        sizes = pg.evaluate("""() => [...document.querySelectorAll('.frame')].map(f => {
          const t = f.querySelector('.title'); if (!t || !(f.classList.contains('has-note') || /s-(flow|diagram|rows|nodes|canvas)/.test(f.className))) return '';
          const lines = () => Math.round(t.getBoundingClientRect().height / parseFloat(getComputedStyle(t).lineHeight));
          for (const s of ['', 'm', 's']) { if (s) t.dataset.size = s; else delete t.dataset.size; if (lines() <= 1) return s; }
          return 's'; })""")
        b.close()
    it2 = iter(sizes)
    html = SEC.sub(lambda m: (lambda z: re.sub(r'(<h2 class="title")', rf'\1 data-size="{z}"', m.group(0), count=1) if z else m.group(0))(next(it2)), html)
    path.write_text(html, encoding="utf-8")
    d = pal.count("dawn")
    print(f"FIX: {len(secs)} slides, {d} Dawn ({d / max(len(secs), 1):.0%}), page numbers, key phrases and title sizes set.")


def review(source, deck, pdf, out):
    from PIL import Image, ImageDraw, ImageFont
    secs = SEC.findall(deck.read_text(encoding="utf-8")); tmp = pathlib.Path(tempfile.mkdtemp())
    for f, n in ((source, "s"), (pdf, "d")): subprocess.run(["pdftoppm", "-jpeg", "-scale-to-x", "1100", "-scale-to-y", "-1", str(f), str(tmp / n)], check=True)
    img = lambda n: {int(re.search(r"-(\d+)\.jpg", x.name).group(1)): x for x in tmp.glob(n + "-*.jpg")}
    S, D, pages = img("s"), img("d"), []
    arrows = SECOND + ("ui",)
    order = sorted(range(len(secs)), key=lambda i: (kind(secs[i]) not in arrows, i))
    font = ImageFont.load_default(22)
    for i in order:
        m = re.search(r'data-src="(\d+)"', secs[i]); n = int(m.group(1)) if m else i + 1
        a, b = Image.open(S[n]) if n in S else None, Image.open(D[i + 1])
        c = Image.new("RGB", (2240, b.height + 70), "white"); dr = ImageDraw.Draw(c)
        if a: c.paste(a, (10, 60))
        c.paste(b, (1130, 60)); dr.text((10, 18), f"Source page {n}", fill="black", font=font)
        dr.text((1130, 18), f"Slide {i + 1} ({kind(secs[i]).replace('ui', 'diagram')})" + ("  CHECK EVERY ARROW" if kind(secs[i]) in arrows else ""), fill="black", font=font); pages.append(c)
    pages[0].save(out / "review.pdf", save_all=True, append_images=pages[1:], resolution=100, quality=85)
    return [i + 1 for i in order if kind(secs[i]) in arrows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deck"); ap.add_argument("--source"); ap.add_argument("--fix", action="store_true"); ap.add_argument("--out", default="out")
    for f in ("links", "dropped", "allow-added"): ap.add_argument("--" + f)
    a = ap.parse_args()
    deck, out, res = pathlib.Path(a.deck).resolve(), pathlib.Path(a.out).resolve(), {}
    near = lambda v, n: str(v) if v else (str(deck.parent / n) if (deck.parent / n).exists() else None)
    if a.fix: fix(deck, bool(a.source))

    def run(name, *cmd):
        print(f"\n== {name}"); sys.stdout.flush()
        res[name] = subprocess.run([sys.executable, *map(str, cmd)]).returncode == 0
    run("render and brand QA", HERE / "render.py", deck, "--out", out)
    if a.source:
        n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", a.source], capture_output=True, text=True, check=True).stdout).group(1))
        opt = [x for f, v in (("--dropped", near(a.dropped, "dropped.txt")), ("--allow-added", near(a.allow_added, "allow-added.txt"))) if v for x in (f, v)]
        run("words", HERE / "compare_words.py", "--source", a.source, "--deck", deck, *opt)
        links = near(a.links, "links.txt")
        if links: run("arrows", HERE / "compare_links.py", "--deck", deck, "--links", links, "--pages", n)
        else: print("\n== arrows\nFAIL: links.txt is missing (see compare_links.py)."); res["arrows"] = False
        pdf = out / f"{deck.stem}.pdf"
        pdf = pdf if pdf.exists() else out / f"{deck.stem}-text.pdf"
        if not pdf.exists(): sys.exit("FAIL: render.py did not produce a PDF.")
        dia = review(pathlib.Path(a.source), deck, pdf, out)
        print(f"\nHUMAN REVIEW: open {out / 'review.pdf'}. Slides with diagrams: {dia or 'none'}. Automatic checks cannot see an arrow that was read wrong.")
    print("\n" + " · ".join(f"{k}: {'OK' if v else 'FAIL'}" for k, v in res.items()))
    sys.exit(0 if all(res.values()) else 1)


if __name__ == "__main__":
    main()
