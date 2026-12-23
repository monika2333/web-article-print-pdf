# Changelog

All notable changes to `web-article-print-pdf` are documented here.
Versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] — 2026-12-23

Initial release.

### Added

- `SKILL.md` with trigger conditions, seven-step production workflow and delivery baseline
- Editorial A4 print-reading-edition design system: cover, two-column contents, numbered sections, figures, sources, reading notes and optional supplemental reading guide
- `scripts/fetch_substack.py` — public Substack post + original image fetcher with direct/proxy fallback and format normalization
- `scripts/render.mjs` — dependency-free headless Chrome CDP printer with webfont/image readiness checks, custom footer, page ranges, cross-platform browser discovery
- `scripts/audit_pdf.py` — A4, bookmarks, images, internal/external links, source-text coverage, TOC page numbers and font audit
- `templates/print.css` — complete print stylesheet including supplemental guide and compact contents feature
- `templates/edition-skeleton.html` — annotated HTML structure for a reading edition
- `templates/guide_build.example.py` — Markdown reading-guide parser and layout example (short path, theme links, glossary, quiz, answers)
- `templates/pages.example.json` — page-number map for the reviewed 22-page example
- QA checklist, pitfalls and design recipe references

### Validated baseline

- 22 A4 pages including a five-page supplemental reading guide (17 pages without it)
- 24 essay sections; 3,337 essay words; 12 figures; 30 unique sources
- 99/99 original prose blocks and all guide blocks covered; 38 bookmarks; 0 unresolved internal links
