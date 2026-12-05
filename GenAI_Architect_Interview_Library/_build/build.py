#!/usr/bin/env python3
"""
Build printable A4 PDFs from the Markdown source of truth.

Usage:
    python _build/build.py                 # build every topic folder
    python _build/build.py 02_Chunking     # build one topic
    python _build/build.py --check         # build + flashcard overflow QA

Per topic folder it builds:
    Cheat_Sheet.md        -> Cheat_Sheet.pdf          (reference-book layout)
    Interview_Answers.md  -> Interview_Answers.pdf    (same layout)
    Flashcards.md         -> Flashcards.pdf          (duplex, 6 cards per A4 sheet, cut lines)

Markdown conventions (see _templates/):
    * Front matter between leading '---' lines: topic, revision, status.
    * Admonitions:  !!! keywords "Title"   !!! trap "Title"   !!! tip "Title"   !!! verify "Title"
    * Flashcards:   '### Card NN · Category' then **Q:** **Recall:** (front)
                    and **Answer:** **Key terms:** **Techniques:** **Example:**
                    **Trade-off:** **Follow-up:** (back).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import markdown
from weasyprint import CSS, HTML

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "_build"
MD_EXT = ["tables", "fenced_code", "attr_list", "md_in_html", "admonition", "sane_lists", "toc"]

FRONT_FIELDS = ["Q", "Recall"]
BACK_FIELDS = ["Answer", "Key terms", "Techniques", "Example", "Trade-off", "Follow-up"]
CARDS_PER_PAGE = 6  # 2 columns x 3 rows, each card 105 x 99 mm
COLS = 2


def split_front_matter(text: str) -> tuple[dict, str]:
    meta: dict = {}
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
        return meta, body
    return meta, text


def md(text: str) -> str:
    return markdown.markdown(text, extensions=MD_EXT)


def page_css(meta: dict, kind: str) -> CSS:
    topic = meta.get("topic", "")
    rev = meta.get("revision", "")
    status = meta.get("status", "")
    label = f"{kind} · Rev {rev}" + (f" · {status}" if status else "")
    return CSS(string=f"""
      @page {{
        @top-left  {{ content: "{topic}"; }}
        @top-right {{ content: "{label}"; }}
      }}
    """)


def build_document(src: Path, kind: str) -> Path:
    meta, body = split_front_matter(src.read_text(encoding="utf-8"))
    html = f"<html><head><meta charset='utf-8'></head><body class='doc'>{md(body)}</body></html>"
    out = src.with_suffix(".pdf")
    HTML(string=html, base_url=str(src.parent)).write_pdf(
        out, stylesheets=[CSS(filename=BUILD / "print.css"), page_css(meta, kind)]
    )
    return out


# ---------------------------------------------------------------- flashcards
CARD_RE = re.compile(r"^###\s+Card\s+(\d+)\s*[·\-|]\s*(.+)$", re.M)
FIELD_RE = re.compile(r"^\*\*(" + "|".join(map(re.escape, FRONT_FIELDS + BACK_FIELDS)) + r"):\*\*\s*", re.M)


def parse_cards(body: str) -> list[dict]:
    cards = []
    matches = list(CARD_RE.finditer(body))
    for i, m in enumerate(matches):
        chunk = body[m.end(): matches[i + 1].start() if i + 1 < len(matches) else len(body)]
        chunk = re.split(r"^##\s", chunk, flags=re.M)[0]  # stop at next section heading
        fields: dict[str, str] = {}
        parts = FIELD_RE.split(chunk)
        for j in range(1, len(parts), 2):
            fields[parts[j]] = parts[j + 1].strip()
        cards.append({"num": m.group(1), "cat": m.group(2).strip(), **fields})
    return cards


def inline(text: str) -> str:
    html = md(text)
    # unwrap a single paragraph to keep cards compact
    if html.count("<p>") == 1 and html.startswith("<p>") and html.endswith("</p>"):
        html = html[3:-4]
    return html


def card_front(c: dict, topic: str) -> str:
    recall = f"<div class='recall'><span>Recall cue</span>{inline(c['Recall'])}</div>" if c.get("Recall") else ""
    return (f"<div class='card front'><div class='chead'><b>#{c['num']}</b><i>{c['cat']}</i></div>"
            f"<div class='q'>{inline(c.get('Q', ''))}</div>{recall}"
            f"<div class='cfoot'>{topic}</div></div>")


def card_back(c: dict, topic: str) -> str:
    rows = "".join(
        f"<div class='f f-{k.split()[0].lower()}'><span>{k}</span>{inline(c[k])}</div>"
        for k in BACK_FIELDS if c.get(k)
    )
    return (f"<div class='card back'><div class='chead'><b>#{c['num']}</b><i>Answer</i></div>"
            f"{rows}<div class='cfoot'>{topic}</div></div>")


def build_flashcards(src: Path, check: bool) -> Path:
    meta, body = split_front_matter(src.read_text(encoding="utf-8"))
    topic = meta.get("topic", "")
    cards = parse_cards(body)
    sheets = []
    for start in range(0, len(cards), CARDS_PER_PAGE):
        group = cards[start:start + CARDS_PER_PAGE]
        group += [None] * (CARDS_PER_PAGE - len(group))
        fronts = [card_front(c, topic) if c else "<div class='card blank'></div>" for c in group]
        # Long-edge duplex: mirror each row left<->right so backs land behind fronts.
        backs_ordered = []
        for r in range(0, CARDS_PER_PAGE, COLS):
            backs_ordered += list(reversed(group[r:r + COLS]))
        backs = [card_back(c, topic) if c else "<div class='card blank'></div>" for c in backs_ordered]
        sheets.append(f"<section class='sheet'>{''.join(fronts)}</section>")
        sheets.append(f"<section class='sheet'>{''.join(backs)}</section>")

    html = f"<html><head><meta charset='utf-8'></head><body class='cards'>{''.join(sheets)}</body></html>"
    out = src.with_suffix(".pdf")
    doc = HTML(string=html).render(stylesheets=[CSS(filename=BUILD / "flashcards.css")])
    doc.write_pdf(out)
    if check:
        overflow_check(src, cards, topic)
    print(f"    {len(cards)} cards -> {len(sheets)} pages (print duplex, flip on long edge)")
    return out


def overflow_check(src: Path, cards: list[dict], topic: str) -> None:
    """Render each card unconstrained and flag those taller than the card box."""
    html = "".join(f"<div class='measure'>{card_front(c, topic)}{card_back(c, topic)}</div>" for c in cards)
    css = [CSS(filename=BUILD / "flashcards.css"),
           CSS(string=".card{height:auto!important;overflow:visible!important}"
                      "@page{size:105mm 1000mm;margin:0}")]
    doc = HTML(string=f"<html><body class='cards measure-mode'>{html}</body></html>").render(stylesheets=css)
    limit_px = 99 / 25.4 * 96  # card height in CSS px
    heights = []

    def walk(box):
        cls = box.element.get("class", "") if getattr(box, "element", None) is not None else ""
        if cls.startswith("card "):
            heights.append((cls, box.margin_height()))
            return
        for child in getattr(box, "children", []):
            walk(child)

    for page in doc.pages:
        walk(page._page_box)
    bad = []
    for idx, (cls, h) in enumerate(heights):
        if h > limit_px:
            bad.append(f"card #{cards[idx // 2]['num']} {cls.split()[1]} ({h / limit_px:.0%} of card)")
    print("    overflow:", "none" if not bad else "; ".join(bad))


def build_topic(folder: Path, check: bool) -> None:
    print(f"[{folder.name}]")
    if folder.name.startswith(("00_", "99_")):
        for src in sorted(folder.glob("*.md")):
            print("   ", build_document(src, "Master Index" if folder.name.startswith("00_") else "Study Planner").name)
        return
    for name, kind in [("Cheat_Sheet.md", "Cheat Sheet"), ("Interview_Answers.md", "Interview Playbook")]:
        if (folder / name).exists():
            print("   ", build_document(folder / name, kind).name)
    if (folder / "Flashcards.md").exists():
        print("   ", build_flashcards(folder / "Flashcards.md", check).name)


def main(argv: list[str]) -> None:
    check = "--check" in argv
    targets = [a for a in argv if not a.startswith("--")]
    folders = [ROOT / t for t in targets] if targets else sorted(
        p for p in ROOT.iterdir() if p.is_dir() and re.match(r"\d\d_", p.name)
    )
    for f in folders:
        build_topic(f, check)


if __name__ == "__main__":
    main(sys.argv[1:])
