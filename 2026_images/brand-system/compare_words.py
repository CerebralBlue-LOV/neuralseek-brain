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
PAGE BY PAGE (v4, 2026-12-23): when every <section> of the deck has data-src="N" (source page), each page is compared only with its own slides,
so a change cannot hide behind the same word on another page. Pages whose slide shows a capture (.window img) are found automatically:
their words may be missing from the text, and are listed as REVIEW so that a person checks that the capture shows them. --image-pages is then ignored.
dropped.txt and allow-added.txt accept "p9: phrase" to limit a line to one page (once).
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


def read_phrases(path):
    """[(page or None, words)] from a file with one phrase per line; "p9: phrase" limits it to page 9."""
    out = []
    for l in (pathlib.Path(path).read_text(encoding="utf-8").splitlines() if path else []):
        m = re.match(r"\s*p(\d+)\s*:\s*(.*)", l)
        ws = norm(m.group(2) if m else l)
        if ws: out.append((int(m.group(1)) if m else None, ws))
    return out


def deck_pages(path):
    """[(slide, source page or None, words, has capture, text blocks)]"""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2100, "height": 2200})
        pg.goto(pathlib.Path(path).resolve().as_uri(), wait_until="networkidle")
        r = pg.evaluate("""() => { document.querySelectorAll('.foot').forEach(e => e.style.display = 'none');
            document.querySelectorAll('.frame small').forEach(e => e.append(' '));
            return [...document.querySelectorAll('.frame')].map((f, i) => [i + 1, f.dataset.src ? +f.dataset.src : null, f.innerText.replace(/\\u00a0/g, ' '), !!f.querySelector('.window img, .dn.ui img'),
              [...f.querySelectorAll('[data-slot]:not(.foot):not(.window)')].map(e => e.innerText)]); }""")
        b.close()
    return [(n, s, norm(t), im, bl) for n, s, t, im, bl in r]


def by_page(a, slides):
    src = collections.defaultdict(list)
    for w, n, _ in source_words(a.source, set()):
        src[n].append((w, n, False))
    total = max(src) if src else 0
    fails, review = 0, []
    for n in sorted({s[1] for s in slides} - set(range(1, total + 1))):
        print(f"p{n}: the source has no such page (data-src)."); fails += 1
    dropped, allowed = read_phrases(a.dropped), read_phrases(a.allow_added)
    used, bad_sent = set(), []
    for n in range(1, total + 1):
        mine = [s for s in slides if s[1] == n]
        if not mine:
            print(f"p{n}: MISSING PAGE, no slide has data-src=\"{n}\"."); fails += 1; continue
        words = src[n]
        for k, (pg, ph) in enumerate(dropped):
            if pg in (None, n):
                cut = remove_phrases(words, [ph]) if pg is None else remove_once(words, ph)
                if len(cut) != len(words): used.add(k)
                words = cut
        ok = collections.Counter(w for pg, ph in allowed if pg in (None, n) for w in ph)
        want, got = collections.Counter(w for w, _, _ in words), collections.Counter(w for s in mine for w in s[2])
        # a hyphen at a line end or a missing space in the PDF joins two words ("yearover year"): accept the same letters
        miss, extra = want - got, got - want - ok
        if miss and extra and sorted("".join(miss.elements())) == sorted("".join(extra.elements())): miss = extra = collections.Counter()
        at = "slide " + ", ".join(str(s[0]) for s in mine)
        # pages with a capture: a changed word can hide behind a word of the capture, so every sentence must exist as it is on the page
        for s in mine:
            if not s[3]: continue
            here = [" " + " ".join(norm(t)) + " " for t in page_texts(a.source, n)] + [" " + " ".join(ph) + " " for pg, ph in allowed if pg in (None, n)]
            for b in s[4]:
                for sent in re.split(r"(?<=[.:?!])\s+|\n+", b):
                    q = " ".join(norm(sent))
                    if q and not any(f" {q} " in h for h in here): print(f"p{n} (slide {s[0]}) NOT ON THE PAGE AS WRITTEN: {sent.strip()}"); bad_sent.append(n)
        if extra: print(f"p{n} ({at}) ADDED: " + " ".join(sorted(extra.elements()))); fails += 1
        if miss and any(s[3] for s in mine): review.append((n, at, " ".join(miss.elements())))
        elif miss: print(f"p{n} ({at}) MISSING: " + " ".join(miss.elements())); fails += 1
    for k, (pg, ph) in enumerate(dropped):
        if k not in used: print(f"WARN: dropped phrase not found in the source: {' '.join(ph)}")
    for n, at, ws in review: print(f"REVIEW p{n} ({at}): these words must be readable in the capture: {ws[:400]}")
    print(f"compared page by page: {total} source pages, {len(slides)} slides, {fails} pages with differences")
    if fails or bad_sent:
        print("FAIL: the deck does not keep the source words. Restore the source text, or list real decoration drops in dropped.txt.")
        sys.exit(1)
    print("OK: every page keeps its words and nothing was added.")


def page_texts(path, n):
    p = pathlib.Path(path)
    if p.suffix.lower() != ".pdf": return [p.read_text(encoding="utf-8").split("\f")[n - 1]]
    return [subprocess.run(["pdftotext", *o, "-f", str(n), "-l", str(n), str(p), "-"], capture_output=True, text=True, check=True).stdout for o in ([], ["-layout"], ["-raw"])]


def remove_once(words, ph):
    for i in range(len(words) - len(ph) + 1):
        if [w for w, _, _ in words[i:i + len(ph)]] == ph: return words[:i] + words[i + len(ph):]
    return words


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
    slides = deck_pages(a.deck)
    if slides and all(s[1] for s in slides):
        return by_page(a, slides)
    print("WARN: add data-src=\"N\" (source page) to every <section> to compare page by page.")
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
