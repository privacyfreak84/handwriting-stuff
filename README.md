# Personal Handwriting Renderer

A stroke-based renderer built around the user's own handwriting samples and reference pages.

## Goal

Generate printable, vector-based pages that preserve the shape, spacing, irregularity, and page-level habits documented in the handwriting design specification. PDF is the first output target. The same vector representation should remain reusable for a future pen-plotter / G-code backend.

## Current status

- Phase 0 project foundation and source preservation: complete in this working bundle.
- Phase 1 capture audit and reference comparison: complete; see [the audit report](reports/phase1/data-audit.md).
- Interactive capture atlas: [open atlas.html](reports/phase1/atlas.html) in a modern browser. It embeds the source path points and works offline.
- Phase 1 contact sheets: `reports/phase1/contact-sheet-01.png` through `contact-sheet-08.png`.
- Phase 2 targeted capture augmentation: not started. The Phase 1 report identifies the remaining coverage gaps.

## Quick start

Requires Python 3.10 or newer. The audit itself uses only the Python standard library.

```bash
python -m unittest discover -s tests -v
python tools/phase1_audit.py data/raw/handwriting-capture-2026-12-04-13-35.json --out reports/phase1
```

The audit command writes a Markdown report, sample and coverage CSVs, a JSON coverage summary, and a self-contained searchable HTML atlas. The contact sheets are a separate visual overview generated during Phase 1.

## Project principles

- Preserve source captures and reference material unchanged.
- Build from recorded pen paths, not a conventional static font.
- Model handwriting variation at page, line, word, glyph, and stroke levels.
- Keep context-dependent letterforms and common joins explicit.
- Make generated output reproducible with a seed while allowing natural variation.
- Validate against the supplied paper photographs, not only against synthetic previews.

## Repository layout

```text
.
├── README.md
├── ROADMAP.md
├── docs/             # design spec, source schema, provenance
├── data/raw/         # immutable capture export, app, conversation and photos
├── reports/phase1/   # audit, CSVs, contact sheets, HTML atlas
├── tools/            # analysis and atlas builder
└── tests/            # audit regression tests
```

See [ROADMAP.md](ROADMAP.md) for the staged engineering plan and [docs/design-spec.md](docs/design-spec.md) for the normalized design specification.