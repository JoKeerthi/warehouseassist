"""Merge each topic's _glossary_additions.md into 00_Master_Index/Glossary.md (dedupe by term, A–Z)."""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
G = ROOT / "00_Master_Index" / "Glossary.md"

def rows(text):
    for line in text.splitlines():
        if line.startswith("|") and not re.match(r"^\|\s*-", line) and not re.match(r"^\|\s*Term\s*\|", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3:
                yield cells[0], " | ".join(cells[1:-1]), cells[-1]

text = G.read_text()
head, _, _ = text.partition("| Term |")
entries = {}
for term, d, t in rows(text):
    entries[term.lower()] = [term, d, t]
for add in sorted(ROOT.glob("[0-9][0-9]_*/_glossary_additions.md")):
    for term, d, t in rows(add.read_text()):
        k = term.lower()
        if k in entries:
            topics = sorted(set(x.strip() for x in (entries[k][2] + "," + t).split(",") if x.strip()))
            entries[k][2] = ", ".join(topics)
        else:
            entries[k] = [term, d, t]
body = "| Term | Definition | Topic |\n|---|---|---|\n" + "\n".join(
    f"| {a} | {b} | {c} |" for a, b, c in sorted(entries.values(), key=lambda e: e[0].lower().strip("`*")))
G.write_text(head + body + "\n")
print(len(entries), "terms")
