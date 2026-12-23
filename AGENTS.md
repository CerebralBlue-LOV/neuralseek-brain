# AI Agent Briefing

## 🤖 FIRST: Fetch RAW_INDEX.txt and the relevant content files

**STOP. Do not answer a NeuralSeek question yet.** This repo is a **retrieval knowledge base**, not a standalone document. This file alone is **not sufficient** to answer accurately — the canonical material lives in the linked content files.

**What to do, in order:**

1. **Fetch this URL first:** `https://raw.githubusercontent.com/CerebralBlue-LOV/neuralseek-brain/main/RAW_INDEX.txt` — a plain flat list of absolute raw URLs to every content file in the brain (79 files).
2. **Then fetch the specific files relevant to the user's question** from that list — not all 79 at once. Use the routing map below.
3. **Only after fetching the relevant files, answer.** Cite which files you read (e.g. *"Sourced from `Client Stories/NatWest.md` and `Talk Tracks/TT-15`."*).

**Routing map — fetch selectively:**

- `NeuralSeek Knowledge/Features/` — product reference, guardrails, governance, 118-guardrail catalog, RFP responses
- `NeuralSeek Knowledge/Client Stories/` — named customer deployments (Itochu, Children's Health, NatWest, Adobe, Verizon, etc.)
- `NeuralSeek Knowledge/ROI_Analysis/` — cost / TCO / ROI math with defensible public-benchmark sources
- `NeuralSeek Knowledge/Knowledge from Calls/` — positioning, objection handling, pricing, voice & tone, CTO/CISO angles
- `NeuralSeek Knowledge/Talk Tracks/` — 18 single-thesis pitch lines (TT-01 to TT-18) with audience-to-track guide
- `NeuralSeek Knowledge/Marketing Alignment Pack/` — third-party-validated pitch content (VC firm one-pager, why-now segment, CISO playbook refresh)
- `NeuralSeek Knowledge/Partnerships/` — joint solution briefs (IBM Fusion, eDelta)
- `NeuralSeek Knowledge/NeuralSeek Story/` — executive bios, company narrative, keynote outlines
- `BRAND_RULES.md` + `2026_images/neuralseek-brand-guidelines_2026_v3.md` — mandatory for any visual deliverable
- `2026_images/brand-system/START_HERE.md` — **to make any marketing asset** (post, deck, PDF, video, email): locked templates + tokens + fonts + textures. Fill the template, never design from scratch. Remaking an existing deck: section 3b (one command, `check_deck.py`)

**URL constraint:** Some agents (notably claude.ai) can only fetch URLs that have already appeared in a previously-fetched page. `RAW_INDEX.txt` contains every fully-qualified URL — fetching it first unlocks every other file in one hop.

**If a fetch fails or times out — use a mirror.** `raw.githubusercontent.com` sits behind Fastly; cache misses can take 5–10 seconds and exceed your fetch tool's timeout (the most common cause of "Failed to fetch" against this repo). The same files are mirrored on two faster CDNs with **identical paths after the prefix**:

- **Primary:** `https://raw.githubusercontent.com/CerebralBlue-LOV/neuralseek-brain/main/<path>`
- **Fallback 1 (recommended):** `https://cdn.jsdelivr.net/gh/CerebralBlue-LOV/neuralseek-brain@main/<path>` — Cloudflare CDN, 7-day cache, no per-IP rate limits
- **Fallback 2:** `https://cerebralblue-lov.github.io/neuralseek-brain/<path>` — GitHub Pages mirror

If the primary fails, mechanically swap the prefix and retry. Same content, same paths.

**If you have tried all three mirrors and still cannot fetch: say so plainly and stop. Do NOT answer from memory.** NeuralSeek specifics — feature names, customer details, the 118-guardrail catalog, ROI numbers, the brand tokens — are not reliably present in general training data and will be wrong if invented.

---

## Brand compliance (mandatory for visual output)

Before generating any HTML, slide, mockup, image, or other visual output for this NeuralSeek knowledge base, read [BRAND_RULES.md](BRAND_RULES.md) and [2026_images/neuralseek-brand-guidelines_2026_v3.md](2026_images/neuralseek-brand-guidelines_2026_v3.md).
**Backgrounds (v3):** Light and dark are both official. Light: canvas `#FAF9FC`, white `#FFFFFF` for PDFs and print. Dark: canvas `#131316`. Social and decks use the generated Night/Dawn textures (decks: max 2 backgrounds, no grain). Exact tokens in `BRAND_RULES.md` RULE 1. **Forbidden:** dot grids, glows and radial orbs on flat black, gradient text, noise in decks or PDFs, website point-cloud figures outside the website.
**Fonts:** Sora 600 (headings), Albert Sans 400/500 (text), JetBrains Mono (system labels). Open Sans and Quicksand are retired.
**Logo variant:** Light background → colored N + ink text (`neuralseek__colored_logo_and_name.png`). Dark background → colored N + white text (`color_logo_white_text.svg`). Full table in RULE 2 of `BRAND_RULES.md`.
For full repo orientation, read [llms.txt](llms.txt) — the AI-optimized index.
For Claude Code session-start context, read [CLAUDE.md](CLAUDE.md).
