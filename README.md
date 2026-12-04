# Personal Handwriting Renderer

A stroke-based renderer built from the user's own handwriting captures and paper-reference photographs.

## Current status

**Phase 1 is complete.** The capture export has been audited and compared with the three paper reference photographs.

- [Development roadmap](ROADMAP.md)
- [Phase 1 summary](reports/phase1-summary.md)

## Phase 1 baseline

| Measure | Result |
| --- | ---: |
| Samples | 159 |
| Unique prompts | 80 |
| Strokes | 480 |
| Pen points | 107,733 |
| Structural validation errors | 0 |
| Pen input | 159/159 |
| Prompts with two repetitions | 79/80 |

All ten digits already appear in prompt text. Rare letters, most uppercase letters, punctuation and technical symbols have weaker coverage. The next step is to inspect actual glyph forms and joins before requesting more samples.

The complete Phase 1 working bundle, including immutable source files, analysis code, test suite, detailed reports, contact sheets and searchable stroke-replay atlas, is supplied separately in this conversation. Raw handwriting data and large generated viewer assets are not committed to this repository at this stage.

## Project principles

- Preserve original capture data and reference material unchanged.
- Build around real pen paths, not a conventional static font.
- Preserve contextual joins and common ligatures.
- Apply correlated variation across page, line, word, glyph and stroke levels.
- Make generation reproducible with a seed.
- Validate against supplied paper pages and printed proofs.

## Next milestone

Build a human-reviewable stroke-to-glyph and ligature annotation workbench. Use it to make a glyph-level coverage report, then collect only specific missing shapes and positional variants.

See [ROADMAP.md](ROADMAP.md) for the staged plan.
