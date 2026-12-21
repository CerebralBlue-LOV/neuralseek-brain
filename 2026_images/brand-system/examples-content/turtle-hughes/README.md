# Turtle & Hughes deck (remake example)

A 23-page PDF ("Turtle & Hughes chatbot: how the agents work") remade into 24 slides with `templates/deck.html`, no CSS added and no information changed.

- `deck.html` + `img/`: filled template (crops from the source PDF at 4x).
- `dropped.txt`: footer and chip text removed, one line each.
- `allow-added.txt`: text repeated on purpose (eyebrow of the continuation slide).

Check it from `brand-system/`:

```bash
python render.py examples-content/turtle-hughes/deck.html --out out
python compare_words.py --source <source.pdf> --deck examples-content/turtle-hughes/deck.html \
  --image-pages 5,6,7,9,11,12,14,15,17,19 --dropped examples-content/turtle-hughes/dropped.txt \
  --allow-added examples-content/turtle-hughes/allow-added.txt
```

Output: `deck.pdf` (flat, share this) and `deck-text.pdf` (selectable text).

Result: 24 slides (16 Night, 8 Dawn), 0 QA errors, 0 word differences. Only source page 13 became two slides (a 3-step flow plus an 8-row table). The source PDF is not stored here.
