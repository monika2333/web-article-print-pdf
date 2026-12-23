#!/usr/bin/env python3
"""Audit a print-reading-edition PDF and optionally its source article.

Examples:
    python audit_pdf.py "final.pdf" --expect-pages 17
    python audit_pdf.py "final.pdf" --expect-pages 17 \
        --html article-print.html --substack-json post.json --body-pages 3-14 \
        --image-spec 1:1,4:1,5:1,6:2 --footer-marker "PRINT READING EDITION"

Checks:
  * page count and A4 page boxes
  * metadata and bookmark outline
  * page images and annotation counts
  * all internal link destinations resolve; unique external URIs
  * if --html: every external href and internal anchor is represented (superset allowed)
  * if --substack-json + --body-pages: every source prose/heading/list item is found
  * if --image-spec: expected image count per printed page (1-based)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from lxml import html as LH
from pypdf import PdfReader
from pypdf.generic import Destination


def alnum(s: str) -> str:
    s = s.casefold()
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff").replace("ﬃ", "ffi").replace("ﬄ", "ffl")
    s = s.replace("ʼ", "'").replace("`", "'")
    return "".join(ch for ch in s if ch.isalnum())


def page_range(spec: str) -> tuple[int, int]:
    m = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", spec)
    if m:
        return int(m.group(1)), int(m.group(2))
    n = int(spec.strip())
    return n, n


def parse_image_spec(spec: str) -> dict[int, int]:
    out: dict[int, int] = {}
    for part in spec.split(","):
        if not part.strip():
            continue
        page, _, count = part.partition(":")
        out[int(page)] = int(count or 1)
    return out


def flatten_outline(items):
    out = []
    for o in items:
        if isinstance(o, list):
            out += flatten_outline(o)
        elif isinstance(o, Destination):
            out.append(o)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--expect-pages", type=int)
    ap.add_argument("--html", help="Built HTML, to compare external hrefs/internal anchors")
    ap.add_argument("--substack-json", help="Original Substack post.json for text-coverage test")
    ap.add_argument("--body-pages", default="3-14", help="1-based page range with article body (default 3-14)")
    ap.add_argument("--footer-marker", default="PRINT READING EDITION", help="Footer line substring to strip before text coverage")
    ap.add_argument("--image-spec", help="e.g. 1:1,4:1,5:1,6:2")
    ap.add_argument("--paper", default="A4", choices=["A4", "Letter"], help="Expected page size (default A4)")
    ap.add_argument("--toc-json", help="pages.json from pagination; checks TOC page numbers are present on page 2")
    args = ap.parse_args()

    pdf_path = Path(args.pdf)
    reader = PdfReader(str(pdf_path))
    errors: list[str] = []
    warnings: list[str] = []

    # Basic pages and size ---------------------------------------------------
    page_count = len(reader.pages)
    target = (594.96, 841.92) if args.paper == "A4" else (612.0, 792.0)
    print(f"file        : {pdf_path.name} ({pdf_path.stat().st_size:,} bytes)")
    print(f"pages       : {page_count}")
    print(f"paper       : {args.paper}, {float(reader.pages[0].mediabox.width):.2f} x {float(reader.pages[0].mediabox.height):.2f} pt")
    if args.expect_pages is not None and page_count != args.expect_pages:
        errors.append(f"page count {page_count} != expected {args.expect_pages}")
    for n, pg in enumerate(reader.pages, 1):
        mb = pg.mediabox
        if abs(float(mb.width) - target[0]) > 0.25 or abs(float(mb.height) - target[1]) > 0.25:
            errors.append(f"page {n} size {float(mb.width):.2f} x {float(mb.height):.2f} pt, not {args.paper}")
    if reader.metadata:
        print(f"title       : {reader.metadata.title}")
        print(f"author      : {reader.metadata.author}")

    # Outline ----------------------------------------------------------------
    outline = flatten_outline(reader.outline)
    print(f"bookmarks   : {len(outline)}")
    for o in outline[:30]:
        print(f"  - {o.title}  -> page {reader.get_destination_page_number(o) + 1}")
    if len(outline) > 30:
        print(f"  ... ({len(outline) - 30} more)")
    if len(outline) == 0:
        warnings.append("PDF has no bookmark outline")

    # Page content inventory --------------------------------------------------
    image_pages: dict[int, int] = {}
    uri_count = 0
    dest_annots = 0
    for n, pg in enumerate(reader.pages, 1):
        icount = len(list(pg.images))
        if icount:
            image_pages[n] = icount
        for a in pg.get("/Annots", []):
            ob = a.get_object()
            act = ob.get("/A")
            if act and act.get("/URI"):
                uri_count += 1
            dest = ob.get("/Dest")
            if dest is None and act and act.get("/S") == "/GoTo":
                dest = act.get("/D")
            if dest is not None:
                dest_annots += 1
    print(f"images      : {sum(image_pages.values())} on pages " + ", ".join(f"{p}×{c}" if c > 1 else str(p) for p, c in image_pages.items()))
    if args.image_spec:
        expected = parse_image_spec(args.image_spec)
        actual = {n: 1 for n in image_pages} | image_pages
        # image_pages only contains non-zero counts, so build full expected check
        for p, c in expected.items():
            got = image_pages.get(p, 0)
            if got != c:
                errors.append(f"page {p}: {got} images, expected {c}")
        extra = {p: c for p, c in image_pages.items() if p not in expected}
        if extra:
            warnings.append(f"unexpected images on pages {extra}")
    print(f"links       : {dest_annots} internal annotations, {uri_count} external annotations")

    # Link targets ------------------------------------------------------------
    nd = {str(k).lstrip("/"): v for k, v in reader.named_destinations.items()}
    unresolved = []
    internal_names = set()
    for n, pg in enumerate(reader.pages, 1):
        for a in pg.get("/Annots", []):
            ob = a.get_object()
            dest = ob.get("/Dest")
            act = ob.get("/A")
            if dest is None and act and act.get("/S") == "/GoTo":
                dest = act.get("/D")
            if dest is None:
                continue
            name = str(dest).lstrip("/")
            internal_names.add(name)
            if name not in nd:
                unresolved.append(f"page {n}: /{name}")
    for u in unresolved:
        errors.append(f"unresolved internal destination {u}")
    print(f"dests       : {len(internal_names)} unique internal targets, {len(unresolved)} unresolved")

    def annotation_uris():
        for pg in reader.pages:
            for a in pg.get("/Annots", []):
                ob = a.get_object()
                act = ob.get("/A")
                if act and act.get("/URI"):
                    yield str(act.get("/URI"))

    pdf_uris = set(annotation_uris())

    if args.html:
        doc = LH.fromstring(Path(args.html).read_text(encoding="utf-8"))
        anchors = doc.xpath("//a[@href]")
        html_ext = {a.get("href") for a in anchors if (a.get("href") or "").startswith(("http://", "https://"))}
        html_int = {a.get("href")[1:] for a in anchors if (a.get("href") or "").startswith("#")}
        missing_ext = html_ext - pdf_uris
        missing_int = html_int - internal_names
        print(f"html links  : {len(html_ext)} unique external, {len(html_int)} internal")
        if missing_ext:
            errors.append(f"HTML external links missing from PDF: {sorted(missing_ext)[:5]}")
        if missing_int:
            errors.append(f"HTML internal links missing from PDF: {sorted(missing_int)[:5]}")

    # Optional source-text coverage ------------------------------------------
    if args.substack_json:
        post = json.loads(Path(args.substack_json).read_text(encoding="utf-8"))
        src = LH.fromstring(post["body_html"])
        children = list(src)
        end = next((i for i, c in enumerate(children) if c.tag == "h2" and "OTHER POSTS" in c.text_content()), len(children))
        blocks = []
        for c in children[:end]:
            if c.tag in ("h2", "p"):
                t = c.text_content().strip()
                if t.startswith("*") and not t.startswith("**"):
                    t = re.sub(r"^\s*\*\s*", "", t)
                if t:
                    blocks.append(t)
            elif c.tag in ("ol", "ul"):
                for li in c.xpath("./li"):
                    if li.text_content().strip():
                        blocks.append(li.text_content().strip())
        a, b = page_range(args.body_pages)
        body_pages = list(range(a - 1, b))
        body_text = []
        for i in body_pages:
            for line in (reader.pages[i].extract_text() or "").splitlines():
                if args.footer_marker and args.footer_marker in line:
                    continue
                body_text.append(line)
        body_norm = alnum("\n".join(body_text))
        missing = []
        for i, t in enumerate(blocks):
            key = alnum(t)
            if len(key) < 3:
                continue
            # A floated drop cap can extract before the opener header; allow
            # the single leading letter to be separated for the first block.
            if key not in body_norm and not (i == 0 and key[1:] in body_norm):
                missing.append(t[:110])
        print(f"text blocks : {len(blocks)} source blocks, {len(missing)} missing in pages {a}-{b}")
        if missing:
            errors.append("source text blocks missing from PDF: " + " | ".join(missing[:3]))
        if blocks and alnum(blocks[-1]) not in body_norm:
            errors.append("last source block not found (article may be truncated)")

    # Optional TOC page-number presence (page 2) ------------------------------
    if args.toc_json:
        toc_pages = json.loads(Path(args.toc_json).read_text(encoding="utf-8"))
        toc_text = reader.pages[1].extract_text() or ""
        for k, v in toc_pages.items():
            if k == "contents":
                continue
            if f"{int(v):02d}" not in toc_text:
                warnings.append(f"TOC page number {v} ({k}) not found on page 2")
        print(f"toc map     : {len(toc_pages)} entries checked on page 2")

    # Fonts -------------------------------------------------------------------
    type0, type3 = set(), 0
    for pg in reader.pages:
        fonts = (pg.get("/Resources", {}) or {}).get("/Font", {})
        for fref in (fonts or {}).values():
            fo = fref.get_object()
            if fo.get("/Subtype") == "/Type0":
                type0.add(str(fo.get("/BaseFont", "?")))
            elif fo.get("/Subtype") == "/Type3":
                type3 += 1
    print(f"fonts       : {len(type0)} Type0 (TrueType/CFF) subsets, {type3} Type3 resources")
    if type0:
        print("              " + ", ".join(sorted(type0)))
    if type3:
        warnings.append(
            "PDF contains Type3 fonts (usually Chrome variable webfonts, vector glyphs). "
            "They print fine; use static TTF/OTF if compact searchable TrueType matters."
        )

    # Verdict -----------------------------------------------------------------
    for w in warnings:
        print("WARN:", w)
    if errors:
        print("\nFAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("\nPASS: basic PDF audit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
