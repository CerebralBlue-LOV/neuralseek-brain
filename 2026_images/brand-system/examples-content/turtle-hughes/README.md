# Turtle & Hughes deck (remake example)

A 23-page PDF ("Turtle & Hughes chatbot: how the agents work") remade into 23 slides with `templates/deck.html`: no CSS added, no words and no arrows changed.

- `deck.html` + `img/`: filled template (crops made with `crop_ui.py`).
- `links.txt`: every arrow of the source, page by page. Slides 3, 7, 8 and 10 show the `diagram` layout (group, real nodes, branch, return).
- `dropped.txt`: footer, chips and the "Guardrails" button removed on purpose.

Check it from `brand-system/`:

```bash
python check_deck.py examples-content/turtle-hughes/deck.html --source <source.pdf> --out out
```

Result: 23 slides (16 Night, 7 Dawn); brand QA, words and arrows OK. The source PDF is not stored here.
