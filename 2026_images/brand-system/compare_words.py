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
Two checks (v3): (1) WORD COUNT, the one that fails: every source word must appear in the deck the same number of times (changed, added,
repeated or dropped words are listed with the source page). pdftotext reads multi-column pages row by row, so (2) ORDER is only a warning
(--strict-order makes it fail). The page number at the end of each source page is ignored.
Exit code 1 if the word count check fails. Prints the source page, the old words and the new words.
"""
import argparse, collections, difflib, pathlib, re, subprocess, sys, unicodedata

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
        ws = norm(pg)
        if ws and ws[-1] == str(n):  # footer page number (decoration)
            ws = ws[:-1]
        for w in ws:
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


def remove_phrases(words, phrases):
    """Remove each dropped phrase (list of words) wherever it appears as a run in one source page."""
    out, i = [], 0
    while i < len(words):
        hit = next((ph for ph in phrases if ph and [w for w, _, _ in words[i:i + len(ph)]] == ph), None)
        if hit:
            i += len(hit)
        else:
            out.append(words[i]); i += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--deck", required=True)
    ap.add_argument("--image-pages", default="")
    ap.add_argument("--dropped")
    ap.add_argument("--allow-added")
    ap.add_argument("--strict-order", action="store_true")
    a = ap.parse_args()
    image_pages = {int(x) for x in a.image_pages.split(",") if x.strip()}
    src = source_words(a.source, image_pages)
    deck = deck_words(a.deck)
    phrases = [norm(l) for l in pathlib.Path(a.dropped).read_text().splitlines() if l.strip()] if a.dropped else []
    src = remove_phrases(src, phrases)
    allowed = set(norm(" ".join(CHROME_ALLOWED + ["Problem", "Solution", "Result"]))) | set(phrases_to_words(a.allow_added))
    # the template prints "01", "02" ... on each slide: one token per slide is page chrome
    seen, deck_clean = set(), []
    for w, n in deck:
        if w == f"{n:02d}" and n not in seen:
            seen.add(n); continue
        deck_clean.append((w, n))
    deck = deck_clean

    # 1) WORD COUNT (fails): same words, same number of times. Image pages are optional (never required, allowed up to their count).
    req, opt, got = collections.Counter(), collections.Counter(), collections.Counter(w for w, _ in deck)
    where_src, where_deck = collections.defaultdict(set), collections.defaultdict(set)
    for w, pg, o in src:
        (opt if o else req)[w] += 1
        if not o: where_src[w].add(pg)
    for w, sl in deck:
        where_deck[w].add(sl)
    problems = []
    for w in sorted(set(req) | set(got)):
        missing = max(0, req[w] - got[w])
        extra = 0 if w in allowed else max(0, got[w] - req[w] - opt[w])  # template chrome words may be added
        if missing:
            problems.append(("MISSING", w, missing, f"source page {sorted(where_src[w])}"))
        if extra:
            problems.append(("ADDED/REPEATED", w, extra, f"deck slide {sorted(where_deck[w])}"))
    sw = [w for w, _, _ in src]
    dw = [w for w, _ in deck]
    print(f"source words: {len(sw)} · deck words: {len(dw)} · word-count differences: {len(problems)}")
    for kind, w, k, where in problems:
        print(f"{kind}: \"{w}\" x{k} ({where})")

    # 2) ORDER (warning): pdftotext reads multi-column pages row by row, so a different order is normal on those pages.
    req_words = [w for w, _, o in src if not o]
    order = difflib.SequenceMatcher(None, req_words, [w for w in dw if w in set(req_words)], autojunk=False)
    ratio = sum(b.size for b in order.get_matching_blocks()) / max(len(req_words), 1)
    print(f"order: {ratio:.0%} of the words keep the source reading order" + ("" if ratio > .8 else " (WARN: check the slide order against the source pages)"))

    if problems or (a.strict_order and ratio < .8):
        print("FAIL: the deck does not keep the source words. Restore the source text, or list real decoration drops in --dropped (one phrase per line).")
        sys.exit(1)
    print("OK: every source word is in the deck the same number of times, and nothing was added.")


if __name__ == "__main__":
    main()
