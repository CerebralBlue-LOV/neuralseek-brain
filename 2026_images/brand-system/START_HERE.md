---
title: NeuralSeek Brand System — START HERE (for any agent or designer)
version: v3 brand system 1.0 (2026-11-27)
status: current
priority: critical
applies_to: [social, linkedin, decks, pdf, one-pager, brochure, video, youtube, reels, email, newsletter, banners]
summary: >-
  Locked templates, tokens, fonts and textures that produce NeuralSeek marketing assets that look the same
  no matter which agent makes them. Fill the template; never design from scratch.
---

# NeuralSeek Brand System: START HERE

**Rule zero: do not design. Fill a template.** Every NeuralSeek marketing asset is made by copying a template from `templates/`, changing only the text inside `[data-slot]` elements and the frame attributes, and rendering it with `render.py`. Layout, fonts, colors, sizes, textures, logo and spacing are locked.

## 1. Pick the template

| You need | Template | Size | Output |
|---|---|---|---|
| LinkedIn / Instagram post (event, webinar, quote, announcement) | `social-post.html` · `data-layout="text"` | 1080×1350 | PNG |
| Company-page product post with a real screenshot | `social-post.html` · `data-layout="product"` | 1080×1350 | PNG |
| Partner post (NeuralSeek × partner) | `social-post.html` · `data-layout="partner"` | 1080×1350 | PNG |
| Diagram: architecture, flow or hub (explains, not UI) | `social-diagram.html` · `data-layout="flow"` or `"hub"` | 1080×1350 | PNG |
| Partner lockup 16:9 (logo × logo, centered) | `social-partner-16x9.html` | 1920×1080 | PNG |
| Builder / customer spotlight (quote + real mAIstro nodes) | `social-spotlight.html` | 1080×1350 | PNG |
| Link post, blog share, text-heavy post | `social-landscape.html` | 1200×627 | PNG |
| Deck (cover, section, statement, close, text, content, flow, diagram, stats, rows, shot, canvas, tall, nodes) | `deck.html` | 1920×1080 | PDF (one page per slide) |
| Solution brief, one-pager, partner brief | `one-pager.html` | Letter, 2 pages | PDF |
| Reels, Shorts, Stories, vertical video cards | `video-9x16.html` (title, caption, end) | 1080×1920 | PNG per frame |
| YouTube / landscape video cards, lower third | `video-16x9.html` (title, end, lower third) | 1920×1080 | PNG per frame (lower third transparent) |
| Newsletter / email header | `email-header.html` | 1200×400 | PNG |

Previews of every template: `previews/`. Not on the list? Ask the brand owner (marketing). Do not invent a new layout.

## 2. Fill it

Change only:
- **Text inside `[data-slot]`.** Wrap exactly ONE key phrase per headline in `<span class="kp">…</span>`.
- **Frame attributes:**
  - `data-palette`: `night` | `dawn` | `aurora` | `bloom` | `ice`.
  - `data-texture`: `silk` | `ribbon`. **`streak` (motion lines) is not allowed in decks** (Francy, 2026-12-21): it fights with text, numbers and screenshots. Social and video: see the texture README.
  - `data-layout`: social post only.
- **Screenshot `src`:** a real file from `2026_images/Product Screenshots/`.
- **Delete** an element you don't need. Never leave it empty.

Or put the copy in a JSON file (see `examples-content/`) and pass `--content`.

Never change: the `<style>` block, `tokens/brand.css`, sizes, positions, fonts, colors, or the scrim (the soft shading that keeps text readable).

## 3. Choose the palette

| Palette | Mode | Use |
|---|---|---|
| `night` | dark | **Default.** Company page, webinars, events, deck cover/section/close, video |
| `dawn` | light | Personal accounts, quotes, product and content slides |
| `aurora` | dark | Product and tech posts (social and video only) |
| `bloom` | dark | Launches and brand events only (social and video only) |
| `ice` | light | Partners and governance on light (social and video only) |

- One palette per campaign.
- Decks: `night` + `dawn` only, max 2 backgrounds. About 70% Night, 30% Dawn (Francy, 2026-12-21). **`check_deck.py --fix` assigns them; do not choose by hand.** Night only: every slide with a real UI crop (`shot`, `canvas`, `tall`, `nodes`), plus cover, section, statement, bignum and close. First and last slide Night; never 3 Dawn in a row.
- Decks: no grid at all: no hairlines crossing the slide and no + markers (only `deck.html`; social keeps its grid).
- PDFs: white, no texture.
- Email: dawn silk, dawn ribbon or ice silk.
- Key phrase in blue (#5281F4, from the Ice palette): only in headlines on light palettes (dawn, ice, white), JSON `"_kp":"blue"`, and only if the word stays legible over the texture. Otherwise violet.

## 3b. Remaking an existing deck or PDF of slides

A PDF or PPTX of slides is a **deck**: use `deck.html`, even if the file arrives as a PDF. Do not change, add or drop information, and that includes the arrows. **One source page = one slide.** Worked example: `examples-content/turtle-hughes/`.

**Steps, in this order**
1. Look at every page as an image, one by one (`pdftoppm -r 100 -jpeg`), not only its text.
2. **Write `links.txt` before building anything**: every arrow or connector of every page, `From > To [label]`; `none` if the page has no arrows; `image` if they live inside a capture that the slide will show. Format in `compare_links.py`. Follow each arrow from its start to its tip: which box does it leave, which box does it reach?
3. Choose the layout of each page with the table below.
4. Copy `templates/deck.html`, keep its `<head>` as it is, and fill the slides. Every `<section>` carries `data-src="N"` (its source page). Keep the relative paths to `tokens/` working.
5. Crop real UI with `crop_ui.py` (nodes: `--list`, then `--box N`; canvases: `--area`; a light panel or table: `--box`). Never pad, paint over or cut a crop.
6. Run **one command** until it ends with everything OK:
   ```bash
   python check_deck.py my-deck.html --source source.pdf --fix --out out
   ```
   First time: install what section 4 lists. `--fix` sets Night/Dawn, texture, page numbers, the violet phrase, the highlighted node and title sizes. Do not choose them by hand.
7. Open `out/review.pdf` (source and slide side by side, diagrams first) and compare every arrow. Tell the person which slides have diagrams, so they check them too.

**Which layout? First row that is true**

| The source page shows | Layout |
|---|---|
| First page with the title / last page with one line and a subtitle | `cover` / `statement` + `.logo` (`close` only if it has a call to action) |
| Real nodes joined by an arrow, each with an explanation | `diagram` with the real crops as nodes (`.dn.ui`), explanations in `.notes` |
| 1 to 6 real nodes with an explanation each, no arrows between them | `nodes` (a text-only row uses `.lab`) |
| A mAIstro canvas or wide UI capture, 2.2:1 to 5:1 | `canvas` (title + `.cap`; two lines: `data-max-lines="2"`) |
| A mAIstro canvas narrower than 2.2:1, with text groups | `tall` (max 5 groups) |
| Boxes joined by arrows in ONE straight chain, 3 to 8 steps | `flow` (6 to 8 steps: `.tiers`) |
| **Any other boxes and arrows**: a branch (YES / NO), a return, two arrows out of one box, a dashed group | `diagram` (max 10 nodes) |
| 2 to 4 big numbers | `stats` |
| Label + text pairs, cards, a table, a worked example, a code block | `rows` (max 8, or 6 with a boxed line `.ask`: a question or the heading of the table) |
| Running text | `text` |

Several of these on one page: the arrows decide the layout; the rest goes in `.notes`. **Boxes joined by arrows never become `rows`.** A page that fits nothing: ask the brand owner. Never invent a layout, add CSS or write `style=`.

**Details**
- **`diagram`:** give each node a cell, `data-at="column,row"` (row `1.5` sits between two rows), in the same relative place as on the source page. One `.dw` per arrow, with its label; `dash` if the source line is dashed; `back` for a return under the row. A dashed group is a `.dgrp` and can receive an arrow; its nodes go in neighboring columns, the first one under the arrow that reaches it. One source arrow that points at a pair of boxes becomes one wire to each. `tokens/deck.js` draws the wires. If the QA says that a wire crosses a node, move nodes to other cells; never drop the arrow.
- **`flow`:** draws a wire from each step to the next. `small.edge` is the label on that wire. Source numbers go in `<small>`.
- **Highlighted node (`.hl`):** set by `--fix`. Do not choose it.
- **Label + text inside one block:** `<strong>Label</strong> · text`.
- **Notes:** callouts, tips and "why" boxes go in `.notes` (1 to 3 `.nb`, optional `.k` label + `.v` text) with class `has-note` on the slide. A numbered list is an `<ol>`; if it takes two blocks, the second starts with `<ol start="3">`. A page is never split because of its notes.
- **Two slides for one page** only if it has two separate diagrams, more than 5 text groups, or a capture taller than 1:1.6. Both slides carry the same `data-src`; the second keeps the eyebrow, has no title, and its eyebrow goes in `allow-added.txt`.
- **Real UI** stays on Night, flat, shown whole. Use the original from `Product Screenshots/` when it exists; a crop of the source PDF otherwise.
- **Logo:** cover and last slide only. Cover without a partner: delete `.joiner` and the partner box. No `neuralseek.com` text.
- **Drop only decoration** (icons, 3D art, repeated footers, chips that repeat names already in the deck) and list it in `dropped.txt`, one phrase per line; `p9: Export` limits a line to page 9. A button or label of the product UI that the crop leaves out is listed too.
- **Never edit the source words to pass a check:** fix the deck. Typos of the source stay; tell the person about them.
- **Two PDFs:** share `deck.pdf` (flat, same color in every viewer). `deck-text.pdf` keeps selectable text but some viewers show it grey. The flat one needs `pip install img2pdf`.

**What the checks see, and what they do not**

| Check | Fails when |
|---|---|
| `render.py` | Text under 24 px, low contrast, overlaps, inline styles, edited CSS, a wire over a node, Night/Dawn rhythm |
| `compare_words.py` | A word is changed, added or missing, page by page. Words inside a capture are listed as REVIEW |
| `compare_links.py` | An arrow of `links.txt` is missing, invented, reversed or relabeled, or a page has no entry |
| **A person, with `review.pdf`** | An arrow was read wrong when writing `links.txt`: no script can see it |

**Prompt to copy**

> Remake the attached presentation with the NeuralSeek brand guidelines: https://github.com/CerebralBlue-LOV/neuralseek-brain, file `2026_images/brand-system/START_HERE.md`, section 3b. Do not change, add or drop information or arrows. Finish only when `check_deck.py` says OK in every check. Give me `deck.pdf`, `review.pdf`, the list of slides with diagrams that I must review, and anything you dropped.

## 4. Render and check

```bash
pip install playwright && python -m playwright install chromium
pip install pillow numpy scipy img2pdf      # decks; remakes also need poppler (pdftotext, pdftoppm)
python render.py templates/social-post.html --content my-post.json --out out/
```

**Decks: use `check_deck.py` instead** (it runs `render.py` and the rest): `python check_deck.py my-deck.html --fix --out out`, plus `--source source.pdf` in a remake (section 3b).

`render.py` exits with an error when:
- the fonts did not load;
- a headline is over its line limit;
- text leaves the safe margin;
- text overlaps the logo or screenshot;
- a palette is not allowed in that format.

**Fix the copy, never the layout.** If a headline does not fit, shorten it, or use `data-size="m"` / `"s"` on the headline.

If you cannot run code (design tools, video editors), use the same files directly:
- **Backgrounds:** `2026_images/textures/{social|landscape|vertical|video-16x9|deck|email}/` at full resolution.
- **Fonts:** `fonts/`.
- **Colors and sizes:** `tokens/brand-tokens.json`.
- **Composition:** copy the matching preview in `previews/` exactly.

## 5. Copy rules (checked by reviewers)

| Element | Limit |
|---|---|
| Headline | Max 3 lines (deck titles 2) |
| Sub | Max 2 lines |
| CTA | One per piece |

- **Voice:** operator nouns: guardrails, policy, lineage, audit, evidence, controls. Tagline: "Governed AI, in production."
- **Never:**
  - em dashes;
  - emojis;
  - "It's not X, it's Y";
  - "the only", "world-class", "best-in-class";
  - exclamation CTAs.
- **Numbers:** only approved customer figures with a source; never demo numbers as results.
- **Images:** real product screenshots only. No stock, robots, brains, fake UI, or website point-cloud figures.
- **Never add:**
  - glows or extra gradients;
  - icons;
  - card grids;
  - other fonts (Inter, Geist, Space Grotesk, Open Sans, Quicksand).

## 6. Files

```
brand-system/
  START_HERE.md            ← this file
  NeuralSeek-Brand-System-for-Agents.pdf   ← visual one-glance reference (for people and vision agents)
  tokens/brand-tokens.json ← colors, fonts, sizes, palettes, texture paths (machine-readable)
  tokens/brand.css         ← locked stylesheet used by every template
  tokens/deck.js           ← locked script of deck.html: draws the diagrams
  fonts/                   ← Sora 600/700, Albert Sans 400/500, JetBrains Mono 400/500 (woff2, SIL OFL: free for commercial use)
  templates/               ← the only layouts allowed
  examples-content/        ← sample JSON copy for render.py
  previews/                ← what each template must look like
  render.py                ← fill + render + QA
  check_deck.py            ← decks: ONE command that fixes, renders, checks and writes review.pdf
  compare_words.py         ← remakes: fails if any source word is changed, added, repeated or dropped (page by page)
  compare_links.py         ← remakes: fails if an arrow is missing, invented, reversed or relabeled
  crop_ui.py               ← crops real nodes and canvases out of a source PDF
../textures/               ← official backgrounds, full resolution (never regenerate)
../NeuralSeek Logos/       ← logo files (white text on dark, ink text on light)
```

Full brand book: [`../neuralseek-brand-guidelines_2026_v3.md`](../neuralseek-brand-guidelines_2026_v3.md). If anything here conflicts with an older file, this folder wins.

## Prompt to give any agent

> Make NeuralSeek marketing assets only with the brand system at https://github.com/CerebralBlue-LOV/neuralseek-brain/tree/main/2026_images/brand-system. Read START_HERE.md first. Pick the template for the format, fill only the [data-slot] text and the palette/texture attributes, and render with render.py (or, without code, use the full-resolution textures, fonts and tokens and match the preview exactly). Do not design new layouts, colors, fonts or effects. Copy: [headline + key phrase], [sub], [CTA], [screenshot file], [palette].
