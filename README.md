# Personal Handwriting Renderer

A stroke-based renderer built around the user's own handwriting samples and reference pages.

## Goal

Generate printable, vector-based pages that preserve the shape, spacing, irregularity, and page-level habits documented in the handwriting design specification. PDF is the first output target. The same vector representation should remain reusable for a future pen-plotter / G-code backend.

## Project principles

- Preserve source captures and reference material unchanged.
- Build from recorded pen paths, not a conventional static font.
- Model handwriting variation at page, line, word, glyph, and stroke levels.
- Keep context-dependent letterforms and common joins explicit.
- Make generated output reproducible with a seed while allowing natural variation.
- Validate against the supplied paper photographs, not only against synthetic previews.

## Current baseline

- Three paper reference photographs supplied in handwritingimages.zip.
- Capture export: 159 samples, 80 prompts, 480 strokes, 107,733 pen points.
- All 159 captured samples report pointer type 'pen'.
- Pressure, tilt, timestamps, and calibrated positions are present.
- 79 prompts have two samples; 'Ex- Cu, Al' has one.
- The repository was initially empty. The detailed phase plan is in ROADMAP.md.

The original capture JSON, HTML capture page, design-spec conversation export, and reference photographs have not yet been committed to this repository. Keep originals read-only when they are added.

## Planned structure

    .
    ├── README.md
    ├── ROADMAP.md
    ├── docs/
    │   ├── design-spec.md
    │   ├── data-format.md
    │   └── architecture.md
    ├── data/
    │   ├── raw/          # immutable source captures and reference assets
    │   ├── processed/    # derived, versioned data
    │   └── annotations/  # glyph segmentation and corrections
    ├── src/
    │   ├── capture/      # import and validation
    │   ├── analysis/     # visual audit and measurements
    │   ├── segmentation/ # word-to-glyph/stroke annotations
    │   ├── model/        # glyph bank and contextual rules
    │   ├── layout/       # page, line, word, and diagram composition
    │   ├── render/       # vector scene and PDF output
    │   └── export/       # future plotter/G-code adapter
    ├── tests/
    └── examples/

The structure is provisional and should be adjusted to the implementation rather than created all at once.
