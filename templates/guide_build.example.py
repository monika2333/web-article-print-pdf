"""Typeset the reader-supplied reading guide into the print edition.

The guide is an independent Markdown supplement, not part of Elad Gil's essay.
Its wording is kept intact; only typographic quotes and print structure change.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
GUIDE_MD = BASE / "AI-10X-in-2027-reading-guide.md"


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def smartify(s: str) -> str:
    """Typographic quotes for an English print page (no wording changes)."""
    s = re.sub(r"(?<=[A-Za-z0-9])'(?=[A-Za-z0-9])", "’", s)
    s = re.sub(r"(?<=[A-Za-z0-9])'(?=\s|[.,;:!?)]|$)", "’", s)
    out = []
    for i, ch in enumerate(s):
        if ch == '"':
            prev = s[i - 1] if i else ""
            nxt = s[i + 1] if i + 1 < len(s) else ""
            opening = (not prev or prev.isspace() or prev in "([{—–-") and nxt and not nxt.isspace()
            out.append("“" if opening else "”")
        else:
            out.append(ch)
    return "".join(out)


def md_inline(text: str) -> str:
    """Escape + smart quotes + **bold** only (the guide uses no other inline syntax)."""
    text = smartify(text)
    parts = re.split(r"(\*\*.*?\*\*)", text)
    out = []
    for part in parts:
        if part.startswith("**") and part.endswith("**") and len(part) >= 4:
            out.append("<strong>" + esc(part[2:-2]) + "</strong>")
        else:
            out.append(esc(part))
    return "".join(out)


def parse_markdown(md: str):
    lines = md.splitlines()
    first_h2 = next(i for i, l in enumerate(lines) if l.startswith("## "))
    head = lines[:first_h2]
    body = lines[first_h2:]

    title = ""
    meta: dict[str, str] = {}
    for line in head:
        if line.startswith("# "):
            title = line[2:].strip()
        m = re.match(r"^- (Author|Published|Original|Note):\s*(.+)$", line.strip())
        if m:
            meta[m.group(1).lower()] = m.group(2).strip()

    blocks: list[tuple] = []
    i = 0
    while i < len(body):
        line = body[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("### "):
            blocks.append(("h3", line[4:].strip()))
            i += 1
        elif line.startswith("## "):
            blocks.append(("h2", line[3:].strip()))
            i += 1
        elif line.strip() == "---":
            blocks.append(("hr",))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(body) and body[i].strip().startswith("|"):
                rows.append(body[i].strip())
                i += 1
            blocks.append(("table", rows))
        elif line.startswith("- "):
            items = []
            while i < len(body) and body[i].startswith("- "):
                items.append(body[i][2:].strip())
                i += 1
            blocks.append(("ul", items))
        elif re.match(r"^\d+\.\s+", line):
            items = []
            while i < len(body) and re.match(r"^\d+\.\s+", body[i]):
                items.append(re.sub(r"^\d+\.\s+", "", body[i], count=1).strip())
                i += 1
            blocks.append(("ol", items))
        else:
            chunk = []
            while (
                i < len(body)
                and body[i].strip()
                and not body[i].startswith(("#", "- ", "|", "---"))
                and not re.match(r"^\d+\.\s+", body[i])
            ):
                chunk.append(body[i].strip())
                i += 1
            blocks.append(("p", " ".join(chunk)))

    sections = []
    for block in blocks:
        if block[0] == "h2":
            m = re.match(r"^(\d+)\.\s+(.*)$", block[1])
            if not m:
                raise ValueError(f"Unexpected guide heading: {block[1]}")
            sections.append({"num": int(m.group(1)), "title": m.group(2), "blocks": []})
        else:
            if not sections:
                raise ValueError("Guide content before first section")
            sections[-1]["blocks"].append(block)

    return title, meta, sections


GUIDE_TITLE, GUIDE_META, GUIDE_SECTIONS = parse_markdown(GUIDE_MD.read_text(encoding="utf-8"))

# Cross-references in the "(the two gaps)" style guide are intentionally kept
# terse. These are the exact essay sections they point to.
_SHORT_PATH_TARGETS = ["#sec-02", "#sec-04", "#sec-11", "#sec-09", "#sec-24"]
_THEME_TARGETS = {
    1: [1, 2, 4, 24],
    2: [3, 5, 6, 12, 13, 14],
    3: [9, 11, 10, 15, 19, 21],
    4: [7, 8, 16, 17, 18, 22],
}


def render_guide_table(rows: list[str]) -> str:
    def cells(row: str) -> list[str]:
        return [c.strip() for c in row.strip().strip("|").split("|")]

    header = cells(rows[0])
    body_rows = []
    for row in rows[2:]:
        cs = cells(row)
        if len(cs) != 2:
            raise ValueError(f"Unexpected glossary row: {row}")
        body_rows.append(
            f'<tr><th scope="row">{md_inline(cs[0])}</th><td>{md_inline(cs[1])}</td></tr>'
        )
    return (
        '<table class="glossary"><thead><tr>'
        f"<th>{md_inline(header[0])}</th><th>{md_inline(header[1])}</th>"
        "</tr></thead><tbody>" + "".join(body_rows) + "</tbody></table>"
    )


def render_reading_tip(text: str) -> str:
    # md text is **Reading tip:** rest
    m = re.match(r"^\*\*Reading tip:\*\*\s*(.*)$", text)
    if not m:
        raise ValueError(f"Unexpected reading tip: {text}")
    return (
        '<aside class="reading-tip"><div class="reading-tip-label">Reading tip</div>'
        f"<p>{md_inline(m.group(1))}</p></aside>"
    )


def render_theme_head(raw: str) -> str:
    m = re.match(r"^Theme\s+(\d+)\.\s*(.*)$", raw)
    if not m:
        raise ValueError(f"Unexpected theme heading: {raw}")
    return (
        f'<h3 class="theme-head"><span class="theme-label">Theme {int(m.group(1)):02d}</span>'
        f'<span class="theme-title">{md_inline(m.group(2))}</span></h3>'
    )


def render_theme_sections(text: str, theme_num: int) -> str:
    m = re.match(r"^Sections:\s*(.*)$", text)
    if not m:
        raise ValueError(f"Unexpected sections line: {text}")
    parts = [p.strip() for p in m.group(1).split(" / ")]
    targets = _THEME_TARGETS[theme_num]
    if len(parts) != len(targets):
        raise ValueError(f"Theme {theme_num}: {len(parts)} refs vs {len(targets)} targets")
    linked = []
    for part, sec in zip(parts, targets):
        linked.append(f'<a href="#sec-{sec:02d}">{md_inline(part)}</a>')
    return (
        '<p class="theme-sections"><span class="theme-sections-label">Sections</span>'
        '<span class="theme-sections-list">' + " / ".join(linked) + "</span></p>"
    )


def render_quiz_question(text: str):
    m = re.match(r"^\*\*(\d+)\.\s*(.*?)\*\*(.*)$", text, re.S)
    if not m:
        return None
    num = int(m.group(1))
    stem = m.group(2).strip()
    rest = m.group(3).strip()
    return num, md_inline(stem), md_inline(rest)


def render_guide_blocks(section: dict) -> str:
    num = section["num"]
    blocks = section["blocks"]
    out: list[str] = []
    i = 0

    if num == 2:
        theme_num = 0
        for block in blocks:
            kind = block[0]
            if kind == "h3":
                if block[1].startswith("Theme "):
                    theme_num += 1
                    out.append(render_theme_head(block[1]))
                else:
                    out.append(f'<h3 class="guide-subhead">{md_inline(block[1])}</h3>')
            elif kind == "p":
                if block[1].startswith("Sections:"):
                    out.append(render_theme_sections(block[1], theme_num))
                elif block[1].startswith("**Reading tip:**"):
                    out.append(render_reading_tip(block[1]))
                else:
                    out.append(f"<p>{md_inline(block[1])}</p>")
            elif kind == "ul":
                lis = "".join(f"<li>{md_inline(x)}</li>" for x in block[1])
                out.append(f'<ul class="article-list guide-list">{lis}</ul>')
            else:
                raise ValueError(f"Unexpected block in guide section 2: {kind}")
        return "\n".join(out)

    if num == 6:
        in_answers = False
        quiz_item_number = 0
        while i < len(blocks):
            kind = blocks[i][0]
            if kind == "hr":
                out.append('<hr class="guide-rule">')
                out.append('<div class="answer-key">')
                in_answers = True
                i += 1
                continue
            if in_answers:
                if kind == "h3":
                    out.append(
                        f'<h3 class="answers-title" id="guide-answers">{md_inline(blocks[i][1])}</h3>'
                    )
                elif kind == "ol":
                    lis = "".join(f"<li>{md_inline(x)}</li>" for x in blocks[i][1])
                    out.append(f'<ol class="answers-list">{lis}</ol>')
                elif kind == "p":
                    out.append(f"<p>{md_inline(blocks[i][1])}</p>")
                else:
                    raise ValueError(f"Unexpected answer block: {kind}")
                i += 1
                continue
            if kind == "p":
                q = render_quiz_question(blocks[i][1])
                if q:
                    qnum, stem, rest = q
                    quiz_item_number += 1
                    item = [
                        f'<div class="quiz-item" id="quiz-{qnum:02d}">',
                        f'<p class="quiz-question"><span class="quiz-num">{qnum:02d}</span>'
                        f'<span class="quiz-stem"><strong>{stem}</strong>{(" " + rest) if rest else ""}</span></p>',
                    ]
                    # Options are the next block if present.
                    if i + 1 < len(blocks) and blocks[i + 1][0] == "ul":
                        options = blocks[i + 1][1]
                        opt_html = []
                        for x in options:
                            m = re.match(r"^([A-D])\.\s+(.*)$", x)
                            if m:
                                opt_html.append(
                                    f'<li><span class="option-letter">{m.group(1)}</span>'
                                    f'<span class="option-text">{md_inline(m.group(2))}</span></li>'
                                )
                            else:
                                opt_html.append(f"<li>{md_inline(x)}</li>")
                        item.append('<ul class="quiz-options">' + "".join(opt_html) + "</ul>")
                        i += 1
                    item.append("</div>")
                    out.append("\n".join(item))
                else:
                    out.append(f'<p class="quiz-intro">{md_inline(blocks[i][1])}</p>')
                i += 1
                continue
            if kind == "h3":
                # Defensive: an Answers heading without a preceding ---
                out.append(f'<h3 class="guide-subhead">{md_inline(blocks[i][1])}</h3>')
                i += 1
                continue
            raise ValueError(f"Unexpected quiz block: {kind}")
        if in_answers:
            out.append("</div>")
        return "\n".join(out)

    # Sections 1, 3, 4, 5: mostly generic flow with a few special blocks.
    while i < len(blocks):
        block = blocks[i]
        kind = block[0]
        if kind == "p":
            text = block[1]
            if num == 1 and text.startswith("**If you have limited time"):
                # Short-path box: title + linked ordered list.
                title = re.sub(r"^\*\*(.*?)\*\*.*$", r"\1", text)
                out.append('<div class="short-path">')
                out.append(f'<p class="short-path-title">{md_inline(title)}</p>')
                if i + 1 < len(blocks) and blocks[i + 1][0] == "ol":
                    items = blocks[i + 1][1]
                    if len(items) != len(_SHORT_PATH_TARGETS):
                        raise ValueError("Unexpected number of short-path items")
                    lis = []
                    for item, target in zip(items, _SHORT_PATH_TARGETS):
                        lis.append(f'<li><a href="{target}">{md_inline(item)}</a></li>')
                    out.append('<ol class="short-path-list">' + "".join(lis) + "</ol>")
                    i += 1
                out.append("</div>")
            else:
                cls = ""
                if num == 5:
                    cls = ' class="critical-intro"'
                out.append(f"<p{cls}>{md_inline(text)}</p>")
        elif kind == "ul":
            lis = "".join(f"<li>{md_inline(x)}</li>" for x in block[1])
            cls = "article-list guide-list"
            if num == 4:
                cls += " idea-list"
            out.append(f'<ul class="{cls}">{lis}</ul>')
        elif kind == "ol":
            lis = "".join(f"<li>{md_inline(x)}</li>" for x in block[1])
            cls = "article-list guide-list"
            if num == 5:
                cls += " critical-list"
            out.append(f'<ol class="{cls}">{lis}</ol>')
        elif kind == "h3":
            if num == 4:
                out.append(f'<h3 class="guide-subhead idea-head">{md_inline(block[1])}</h3>')
            else:
                out.append(f'<h3 class="guide-subhead">{md_inline(block[1])}</h3>')
        elif kind == "table":
            out.append(render_guide_table(block[1]))
        elif kind == "hr":
            out.append('<hr class="guide-rule">')
        else:
            raise ValueError(f"Unexpected guide block {kind} in section {num}")
        i += 1
    return "\n".join(out)


def build_guide_html() -> tuple[str, dict]:
    # The hand-made guide metadata bullets are the top four list items.
    note = smartify(GUIDE_META.get("note", ""))
    author = smartify(GUIDE_META.get("author", "Elad Gil (Silicon Valley investor)"))
    original = GUIDE_META.get("original", "https://blog.eladgil.com/p/ai-10x-in-2027")
    public_url = re.sub(r"^https?://", "", original)

    sections_html = []
    for sec in GUIDE_SECTIONS:
        body = render_guide_blocks(sec)
        sections_html.append(
            f'<section class="section guide-section" id="guide-{sec["num"]:02d}">'
            f'<div class="section-head"><span class="sec-num">{sec["num"]:02d}</span>'
            f'<h2>{md_inline(sec["title"])}</h2></div>\n{body}\n</section>'
        )

    html_out = f"""
<section class="guide" id="guide" aria-label="Reading guide">
  <header class="guide-opener">
    <div class="guide-kicker">Reader’s Companion</div>
    <h1 class="guide-title">A reading guide<br><span class="italic">to AI <span class="accent">10X</span> in 2027</span></h1>
    <p class="guide-deck">Main idea, key points by theme, glossary, difficult ideas, critical questions and a self-check quiz.</p>
    <div class="guide-meta">
      <span><span class="guide-meta-label">Essay by</span> {esc(author)}</span><span class="sep"></span>
      <span><span class="guide-meta-label">Published</span> 17 December 2026</span><span class="sep"></span>
      <span><span class="guide-meta-label">Original</span> <a href="{html.escape(original, quote=True)}">{esc(public_url)}</a></span>
    </div>
    <aside class="guide-note">
      <div class="guide-note-label">A note on this guide</div>
      <p>{esc(note)}</p>
      <p class="guide-provenance">Supplemental reading guide · supplied for this edition · not part of the original essay</p>
    </aside>
  </header>
  <div class="guide-body">
  {"".join(sections_html)}
  </div>
</section>
"""
    meta = {
        "title": GUIDE_TITLE,
        "author": author,
        "note": note,
        "original": original,
        "sections": [
            {"num": s["num"], "title": s["title"], "id": f"guide-{s['num']:02d}"}
            for s in GUIDE_SECTIONS
        ],
    }
    return html_out, meta


GUIDE_HTML, GUIDE_INFO = build_guide_html()
GUIDE_WORDS = len(
    re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", GUIDE_MD.read_text(encoding="utf-8"))
)


if __name__ == "__main__":
    print(GUIDE_HTML[:2000])
    print("...")
    print("Sections:", GUIDE_INFO["sections"])
