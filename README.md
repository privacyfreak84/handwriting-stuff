# Personal Handwriting Renderer

A stroke-based renderer built from the user's own handwriting captures and paper-reference photographs.

## Current status

**Phase 1 is complete.** The capture export has been audited, all 159 samples are browsable in a self-contained local HTML atlas, and the digit/letter coverage has been compared against the earlier design brief.

- [Development roadmap](ROADMAP.md)
- [Phase 1 audit report](reports/phase1/data-audit.md)
- [Design specification](docs/design-spec.md)
- [Capture data format](docs/data-format.md)
- [Raw source inventory and SHA-256 hashes](docs/source-inventory.md)

## Phase 1 baseline

| Measure | Result |
| --- | ---: |
| Samples | 159 |
| Unique prompts | 80 |
| Strokes | 480 |
| Pen points | 107,733 |
| Structural validation errors | 0 |
| Pointer type | Pen, 159/159 |
| Prompts with two repetitions | 79/80 |

All ten digits appear in the current prompt text. The old design-spec note saying that 0 and 6–9 were missing is stale. Low-frequency letters, capitals, punctuation and technical symbols still need attention.

## Run the audit locally

Requires Python 3.10 or newer. The audit tool uses only the Python standard library.

    python -m unittest discover -s tests -v
    python tools/phase1_audit.py data/raw/handwriting-capture-2026-12-04-13-35.json --out reports/phase1

The self-contained reports/phase1/atlas.html embeds the captured paths and is generated locally. It is intentionally not tracked in Git because it is a multi-megabyte derived viewer. Eight PNG contact sheets are included in the downloadable Phase 1 bundle.

## Project principles

- Preserve original capture data and reference material unchanged.
- Use recorded pen paths as the foundation, not a conventional static font.
- Preserve contextual joins and common ligatures.
- Apply correlated variation across page, line, word, glyph and stroke levels.
- Make generation reproducible with a seed.
- Validate against the supplied paper pages and physical print proofs.

## Repository layout

    docs/             design target, schema and source provenance
    data/raw/         instructions for adding immutable local source files
    tools/            audit and atlas-generation code
    tests/            regression tests
    reports/phase1/   audit, CSV coverage reports and sample manifest

The complete local Phase 1 bundle contains the original source material, searchable atlas and contact sheets, in addition to the repository-tracked project files.
