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
| Deck (cover, section, statement, close, text, content, flow, stats, rows, shot, canvas, tall, nodes) | `deck.html` | 1920×1080 | PDF (one page per slide) |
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
- Decks: `night` + `dawn` only, max 2 backgrounds. **Night by default (about 70%).** Dawn is the light break, about 30% (Francy, 2026-12-21). **Dawn allowed:** `text`, `content`, `split`, and `flow`, `stats`, `rows` (no real UI in them). **Night only:** every slide that carries a real product UI crop (`shot`, `canvas`, `tall`, `nodes`), plus cover, section, statement, bignum and close. A diagram deck reaches about 30% Dawn through flows, stats and rows. First and last slide Night; never 3 Dawn in a row.
- Decks: no grid at all: no hairlines crossing the slide and no + markers (only `deck.html`; social keeps its grid).
- PDFs: white, no texture.
- Email: dawn silk, dawn ribbon or ice silk.
- Key phrase in blue (#5281F4, from the Ice palette): only in headlines on light palettes (dawn, ice, white), JSON `"_kp":"blue"`, and only if the word stays legible over the texture. Otherwise violet.

## 3b. Remaking an existing deck or PDF of slides

A PDF or PPTX of slides is a **deck**: use `deck.html`, even if the file arrives as a PDF. Do not change, add or drop information.
1. Look at every page as an image (`pdftoppm -r 60 -jpeg`), not only the text: diagrams carry information.
2. Map each source page to one slide type: `cover`, `section`, `statement`, `close`, `text` (explanation), `flow` (steps left to right: 3 to 5 in one row, 6 to 8 in two tiers; optional dashed group and wire labels), `stats` (2 to 4 big numbers in columns, never cards), `shot` (one real screenshot + text), `rows` (a table: mono label + text per row, max 8, or 6 with a boxed question line; optional code block; worked examples, safeguards, glossaries), `canvas` (ONE wide capture, 2.2:1 or wider, across the full width; title + one line), `tall` (a capture narrower than 2.2:1 on the left at full height + up to 5 text groups on the right: mAIstro canvases of 10 to 20 nodes), `nodes` (rows of real node crops + text, max 6).
   - **Notes (support text under a diagram).** `flow`, `nodes`, `canvas` and `rows` take 1 to 3 note blocks at the foot (`.notes > .nb`, optional mono `.k` label + `.v` text at 24 px) and the slide gets class `has-note`. Use them for the callouts, tips and "why" boxes that sit under a diagram on the source page, in source order. **Never split a page into 2 slides just for its callouts.** Two or more flows or diagrams on one page are the only other reason to split; the continuation keeps the eyebrow and has no title. `render.py` fails more than 3 note blocks or `.notes` on any other layout.
3. Real product UI (canvases, node lists) stays as a clean crop, flat, 1 px border, 8 px radius, on Night. Never put a dark crop on Dawn. Use the original capture from `Product Screenshots/` when it exists; a crop from the source PDF only at 2x or more.
4. **One source page = one slide.** A page that fits a type is never split, and a title is never repeated on a second slide. Only a page that fits no type, or a canvas too tall for the band, may become two slides (for a canvas: left half and right half of the SAME capture). Otherwise ask the brand owner. Never invent a layout or add CSS.
   - Canvas rule (one slide in almost every case): measure the capture. **2.2:1 or wider → `canvas`. Narrower → `tall`**, with the source groups as `.g` (label `.k` + text `.v`, max 5). `render.py` fails a canvas under 2.2:1, a tall at 2.2:1 or wider, and more than 5 groups. **Two slides only if** the page has more than 5 text groups, or the capture is taller than 1:1.6; then show the top half and the bottom half of the SAME capture, keep the groups in source order, and put the title on the first slide only (the second keeps just the eyebrow). Never repeat a title.
   - Canvas: use the original capture from `Product Screenshots/` or the highest-resolution render of the page, shown whole and never stretched. `render.py` fails an image under 1100x330 px on a canvas slide or upscaled more than 1.05x.
   - Flow with 6 to 8 steps: two tiers (`.tiers`), up to 4 steps each, read left to right then the second tier; `.grp` for a dashed group of 2 steps (its label goes in `.bound-label`); `small.edge` for a label on the wire to the next step. Steps keep the source number in `<small>`. A page with 8 nodes is ONE slide.
   - Close slide: the CTA is optional. If the source has no call to action, delete `.cta` (never invent one). The last slide is always Night.
   - Logo (Francy, 2026-12-21): the NeuralSeek logo replaces the `neuralseek.com` text. It goes on the cover (lockup) and the close slide; it is not required on every slide, and the URL text is not used. Other slides carry only the page number.
5. Drop only decoration (icons, 3D art, repeated footers, colored box outlines) and list each drop in a short note.
6. Run `render.py`; it checks size (24 px min), 4 bullets max, logo overlap, safe margin, image size and the Night/Dawn rhythm.
7. Run the word check. It fails if any phrase is changed, shortened, added or repeated:
   ```bash
   pdftotext -layout source.pdf - | head   # sanity check that the PDF has text
   python compare_words.py --source source.pdf --deck my-deck.html --image-pages 5,7 --dropped dropped.txt
   ```
   `--image-pages`: source pages whose text lives inside a screenshot or canvas. `dropped.txt`: one phrase per line of real decoration you removed (repeated footers; each line is removed wherever it appears in the source, and the page number at the end of each source page is ignored). The check counts words (every source word, the same number of times); the reading order is only a warning, because `pdftotext` reads multi-column pages row by row. A changed word can hide only if the same word also appears on an `--image-pages` page. Do not edit the source words to make it pass: fix the deck.

**Limits found remaking a real deck (Turtle & Hughes, 2026-12-21; example in `examples-content/turtle-hughes/`).**
- `flow` cannot branch: a routing page becomes `rows`.
- `close` has no subtitle slot: if the last page has one, use `statement`.
- A `flow` with a 2-line title and `has-note` puts the steps close under the title. Keep titles to one line when the page has notes.
- Node crops for `nodes` must be 7.9:1 and use real page pixels; never pad by edge replication (it leaves streaks).
- Decks render **two PDFs**: `deck.pdf` is flat (one image per slide, same color in every viewer: **share this one**) and `deck-text.pdf` keeps selectable text. Viewers blend the semi-transparent scrim differently, so the text PDF can look grey, dull or grainy outside the browser. The flat PDF needs `pip install img2pdf`; without it `render.py` warns and writes only `deck-text.pdf`. Textures carry no grain.
- Night keeps the brand color: `flow`, `canvas` and `rows` use a light scrim on Night (38, 25 and 28%). Do not darken it; 38% is the lowest flow value that passes the contrast QA.
- A continuation slide repeats the eyebrow: list it in `--allow-added allow-added.txt` (one phrase per line).
- Cover without a partner: keep only the NeuralSeek logo lockup (delete `.joiner` and the partner box). Agent or tool chips that only repeat names already in the text are decoration: list them in `dropped.txt`.
- A page with a table plus a list of steps stays ONE slide: use `rows` with 2 note blocks; never split a page only for its notes.

## 4. Render and check

```bash
pip install playwright && python -m playwright install chromium
python render.py templates/social-post.html --content my-post.json --out out/
```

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
  fonts/                   ← Sora 600/700, Albert Sans 400/500, JetBrains Mono 400/500 (woff2, SIL OFL: free for commercial use)
  templates/               ← the only layouts allowed
  examples-content/        ← sample JSON copy for render.py
  previews/                ← what each template must look like
  render.py                ← fill + render + QA
  compare_words.py         ← remakes: fails if any source word is changed, added, repeated or dropped
../textures/               ← official backgrounds, full resolution (never regenerate)
../NeuralSeek Logos/       ← logo files (white text on dark, ink text on light)
```

Full brand book: [`../neuralseek-brand-guidelines_2026_v3.md`](../neuralseek-brand-guidelines_2026_v3.md). If anything here conflicts with an older file, this folder wins.

## Prompt to give any agent

> Make NeuralSeek marketing assets only with the brand system at https://github.com/CerebralBlue-LOV/neuralseek-brain/tree/main/2026_images/brand-system. Read START_HERE.md first. Pick the template for the format, fill only the [data-slot] text and the palette/texture attributes, and render with render.py (or, without code, use the full-resolution textures, fonts and tokens and match the preview exactly). Do not design new layouts, colors, fonts or effects. Copy: [headline + key phrase], [sub], [CTA], [screenshot file], [palette].
