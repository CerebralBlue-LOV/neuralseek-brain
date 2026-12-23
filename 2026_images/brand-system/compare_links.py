#!/usr/bin/env python3
"""
NeuralSeek brand: connection comparator. Words can be right and the diagram still wrong. This checks every arrow.

  python compare_links.py --deck my-deck.html --links links.txt

links.txt is written BEFORE building the deck, looking at each source page as an image (one entry per source page, all pages):
  p1: none                                   no boxes joined by arrows on this page
  p5: image                                  the arrows live inside a real capture that the slide shows
  p3:                                        one line per arrow, exact names from the page: From > To [label]
    Read invoice > Match order
    Match order > Approve [match]
    Match order > Exception [no match]
    Pay > Month end jobs [nightly]
A line or connector without arrowhead between two steps also counts: write it in reading order.
One arrow that points at a pair of boxes (YES / NO): write one arrow to each box and tell the person.
A dashed box that receives an arrow is a target too: use its label as the name.

The deck side is read from the slides (data-src = source page): flow = each step to the next one; diagram = its .dw wires.
Fails if an arrow is missing, invented, reversed or has another label, and if a page has no entry. Exit code 1 on failure.
"""
import argparse, pathlib, re, sys, unicodedata

DECK_JS = """() => [...document.querySelectorAll('.frame')].map((f, i) => {
  const name = e => { const c = e.cloneNode(true); c.querySelectorAll('small').forEach(s => s.remove()); return c.textContent.trim(); };
  const out = [];
  if (f.classList.contains('s-diagram')) {
    const N = {};
    f.querySelectorAll('.dn').forEach(n => N[n.dataset.id] = n.querySelector('img') ? n.querySelector('img').alt : name(n.querySelector('.nm')));
    f.querySelectorAll('.dgrp').forEach(n => N[n.dataset.id] = n.textContent.trim());
    f.querySelectorAll('.dw').forEach(w => out.push([N[w.dataset.from] || '?', N[w.dataset.to] || '?', w.textContent.trim()]));
  }
  if (f.classList.contains('s-flow')) {
    const st = [...f.querySelectorAll('.step')];
    st.slice(0, -1).forEach((s, k) => out.push([name(s.querySelector('.node')), name(st[k + 1].querySelector('.node')), (s.querySelector('.edge') || { textContent: '' }).textContent.trim()]));
  }
  return { slide: i + 1, src: f.dataset.src ? +f.dataset.src : null, links: out, image: !!f.querySelector('.window img') };
})"""


def key(t):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", t).lower().replace("_", " ")))


def read_links(path):
    pages, cur = {}, None
    for no, raw in enumerate(pathlib.Path(path).read_text(encoding="utf-8").splitlines(), 1):
        l = raw.strip()
        if not l or l.startswith("#"):
            continue
        m = re.match(r"p(\d+)\s*:\s*(.*)$", l)
        if m:
            cur = int(m.group(1)); pages.setdefault(cur, {"mode": "links", "links": []}); l = m.group(2).strip()
            if l.lower() in ("none", "image"):
                pages[cur]["mode"] = l.lower(); continue
            if not l: continue
        a = re.match(r"(.+?)\s*(?:->|→|>)\s*(.+?)\s*(?:\[(.*)\])?$", l)
        if not a or cur is None:
            sys.exit(f"links.txt line {no}: cannot read \"{raw}\". Use: From > To [label]")
        pages[cur]["links"].append((a.group(1), a.group(2), a.group(3) or ""))
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True); ap.add_argument("--links", required=True)
    ap.add_argument("--pages", type=int, help="number of source pages")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        pg.goto(pathlib.Path(a.deck).resolve().as_uri(), wait_until="load"); deck = pg.evaluate(DECK_JS); b.close()
    want, bad = read_links(a.links), []
    if any(d["src"] is None for d in deck):
        sys.exit("FAIL: every <section> needs data-src=\"N\" (source page).")
    for n in sorted(set(want) | {d["src"] for d in deck} | set(range(1, (a.pages or 0) + 1))):
        sl = [d for d in deck if d["src"] == n]
        if n not in want:
            bad.append(f"p{n}: no entry in links.txt (write its arrows, none or image)."); continue
        w = want[n]; got = [tuple(l) for d in sl for l in d["links"]]
        if w["mode"] == "links" and not w["links"]:
            bad.append(f"p{n}: empty entry. Write the arrows, none or image.")
        if w["mode"] == "image" and not any(d["image"] for d in sl):
            bad.append(f"p{n}: marked image, but its slide shows no capture.")
        k = lambda l: (key(l[0]), key(l[1]), key(l[2]))
        W, G = {k(l): l for l in w["links"]}, {k(l): l for l in got}
        t = lambda l: f"{l[0]} > {l[1]}" + (f" [{l[2]}]" if l[2] else "")
        bad += [f"p{n}: MISSING arrow {t(W[x])}" for x in W if x not in G]
        bad += [f"p{n}: INVENTED arrow {t(G[x])}" for x in G if x not in W]
    for x in bad: print(x)
    if bad:
        print("FAIL: the slide does not have the arrows of the source page. A page with branches or returns uses the diagram layout, never flow or rows.")
        sys.exit(1)
    print(f"OK: {sum(len(v['links']) for v in want.values())} arrows match on {len(want)} pages.")


if __name__ == "__main__":
    main()
