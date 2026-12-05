# GenAI Architect Interview Library

An interview **recall system** for Senior, Lead and Principal Generative AI Architect roles. It is not a tutorial.
Each topic has three outputs: a printable **cheat sheet**, duplex **flashcards** and an L1/L2/L3 **answer playbook**.

**Start here:** `00_Master_Index/Interview_Knowledge_Roadmap.md` · progress: `00_Master_Index/Topic_Progress_Tracker.md`

**Status:** Phase 1 (proposal). `02_Chunking/` is the **sample** for format approval.

## Build PDFs

```bash
pip install markdown weasyprint
python _build/build.py                 # all topics
python _build/build.py 02_Chunking     # one topic
python _build/build.py 02_Chunking --check   # + flashcard overflow check
```

Markdown is the source of truth. Never edit the PDFs.

## Printing

| File | Settings |
|---|---|
| `Cheat_Sheet.pdf`, `Interview_Answers.pdf` | A4, 100% / actual size, duplex optional |
| `Flashcards.pdf` | A4, **100% / actual size**, **duplex, flip on long edge**. Cut along the dashed lines (6 cards per sheet, 105 × 99 mm). Thicker paper (160–200 gsm) is recommended. |

Before printing a whole deck, print one sheet to check that your printer aligns fronts and backs.

## Authoring conventions

Templates are in `_templates/`.
- Boxes: `!!! keywords`, `!!! trap`, `!!! verify`, `!!! tip`, and `!!! l1` / `l2` / `l3` for playbooks.
- Do not put fenced code inside a box.
- Tags: `<span class="tag core|learn|emerging|preview|deprecated">`.
