#!/usr/bin/env python3
"""
NeuralSeek brand: word comparator. Checks that a remade deck keeps the SOURCE words, nothing more, nothing less.

  python compare_words.py --source source.pdf --deck deck.html [--image-pages 5,7] [--dropped dropped.txt] [--allow-added extra.txt]

Rules (Francy, 2026-12-21): a remake may only drop decoration. Any changed, rewritten, added or repeated word fails.
  - Source = text of the source PDF (pdftotext, one page at a time) or a .txt / .md file.
  - Deck = every visible text of the deck.html (fills and all, after render.py's FILL step is not needed: pass the final html).
  - Case, punctuation, dashes, quotes and line breaks are ignored. A typo fix or a reworded phrase is a change.
  - --image-pages: source pages whose text lives inside a screenshot or canvas (words may be missing from the deck; never required).
  - --dropped: one phrase per line of source text allowed to disappear (repeated footers, decoration). List every drop.
  - --allow-added: extra phrases allowed in the deck. Built in: neuralseek.com, page numbers, Problem / Solution / Result labels.
Exit code 1 if anything fails. Prints the source page, the old words and the new words.
"""
import argparse, difflib, pathlib, re, subprocess, sys, unicodedata

CHROME_ALLOWED = ["neuralseek.com"]
TOKEN = re.compile(r"[a-z0-9]+(?:['_./@:%+][a-z0-9]+)*")  # hyphens split words: plain-English = plain English


def norm(text):
    t = unicodedata.normalize("NFKC", text).lower()
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u2013", " ").replace("\u2014", " ")
    t = t.replace("-", " ")  # a hyphen, also one broken at a line end, only separates words
    return TOKEN.findall(t)


def source_words(path, image_pages):
    p = pathlib.Path(path)
    if p.suffix.lower() == ".pdf":
        raw = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True, check=True).stdout
        pages = raw.split("\f")
        if pages and not pages[-1].strip():
            pages = pages[:-1]
    else:
        pages = p.read_text().split("\f")
    words = []  # (word, page, optional)
    for n, pg in enumerate(pages, 1):
        for w in norm(pg):
            words.append((w, n, n in image_pages))
    return words


def deck_words(path):
    from playwright.sync_api import sync_playwright
    src = pathlib.Path(path).resolve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2100, "height": 2200})
        pg.goto(src.as_uri(), wait_until="networkidle")
        slides = pg.evaluate("""() => {
            document.querySelectorAll('.grid,.url,.foot').forEach(e => e.style.display = 'none');
            return [...document.querySelectorAll('.frame')].map(f => f.innerText);
        }""")
        b.close()
    return [(w, n) for n, s in enumerate(slides, 1) for w in norm(s)]


def phrases_to_words(path):
    if not path:
        return []
    return norm(pathlib.Path(path).read_text())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--deck", required=True)
    ap.add_argument("--image-pages", default="")
    ap.add_argument("--dropped")
    ap.add_argument("--allow-added")
    a = ap.parse_args()
    image_pages = {int(x) for x in a.image_pages.split(",") if x.strip()}
    src = source_words(a.source, image_pages)
    deck = deck_words(a.deck)
    dropped = set(phrases_to_words(a.dropped))
    allowed = set(norm(" ".join(CHROME_ALLOWED + ["Problem", "Solution", "Result"]))) | set(phrases_to_words(a.allow_added))
    # page numbers 01, 02 ... added by the template
    page_nums = {f"{i:02d}" for i in range(1, 100)} | {str(i) for i in range(1, 100)}

    sw = [w for w, _, _ in src]
    dw = [w for w, _ in deck]
    sm = difflib.SequenceMatcher(None, sw, dw, autojunk=False)
    problems = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        old = src[i1:i2]
        new = deck[j1:j2]
        # missing words: allowed when optional (image pages) or declared as dropped
        missing = [(w, pg) for w, pg, opt in old if not opt and w not in dropped]
        # added words: allowed when template chrome or declared
        added = [(w, sl) for w, sl in new if w not in allowed and not (w in page_nums and w not in set(sw))]
        if not missing and not added:
            continue
        pages = sorted({pg for _, pg in missing}) or ["-"]
        slides = sorted({sl for _, sl in added}) or ["-"]
        kind = "CHANGED" if missing and added else ("MISSING" if missing else "ADDED")
        problems.append((kind, pages, slides, " ".join(w for w, _ in missing), " ".join(w for w, _ in added)))

    print(f"source words: {len(sw)} · deck words: {len(dw)} · differences: {len(problems)}")
    for kind, pages, slides, old, new in problems:
        print(f"{kind}: source page {pages} / deck slide {slides}")
        if old: print(f"   source: {old[:240]}")
        if new: print(f"   deck:   {new[:240]}")
    if problems:
        print("FAIL: the deck does not keep the source words. Restore the source text, or list real decoration drops in --dropped.")
        sys.exit(1)
    print("OK: every source word is in the deck, in order, and nothing was added.")


if __name__ == "__main__":
    main()
