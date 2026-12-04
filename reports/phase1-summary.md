# Phase 1 — Capture audit and reference comparison

**Status:** Complete  
**Audit date:** 4 December 2026  
**Input:** the user's supplied capture export, capture HTML, Claude conversation/design brief, and three paper photographs.

## Dataset inventory

| Measure | Result |
|---|---:|
| Captured samples | 159 |
| Unique prompts | 80 |
| Pen-down/pen-up strokes | 480 |
| Recorded pen points | 107,733 |
| Samples reporting pointer type pen | 159 / 159 |
| Prompts with two repetitions | 79 / 80 |
| Prompts with one repetition | Ex- Cu, Al |

Each point contains six numeric values: calibrated x/y in millimetres, elapsed time in milliseconds, pressure (0–1), and tiltX/tiltY in degrees. All points have the expected shape, timestamps are ordered, and coordinates remain within the nominal tablet area. The capture records an XP-Pen Deco Fun S.

## Findings

1. **Raw data quality is good.** The complete export parses and validates. Raw files remain immutable; any cleanup or annotations belong in derived data.
2. **Stroke count is not glyph count.** A continuous path can contain several connected letters, and one character may use multiple strokes. Segmentation requires visual review.
3. **The old digit gap note is stale.** All ten digits 0–9 are present in prompt text, once each. Text presence does not yet establish good glyph-shape or positional coverage.
4. **Coverage is uneven.** The rarest lowercase prompt letters are q and z (one prompt each), j (two), x (four), v and k (five each), and w (six). Only A, B, C, D, E, F, I, M, O, S and T occur as uppercase prompts. Punctuation coverage is limited; mathematical notation, Greek letters and circuit symbols are essentially absent.
5. **An isolated mark needs annotation.** Insulators pass 1 contains a tiny isolated stroke about 61 mm away from the main word strokes. It is flagged for review; the original point data has not been changed.
6. **Do not scale from whole-word bounding boxes.** The capture has calibration metadata and independent X/Y scales, but physical x-height needs glyph-level baseline/height measurements before any global size correction.
7. **The paper references contain page-level information absent from tablet samples.** They show unruled sheets, blue body writing and diagrams, thin dark headings, uneven spacing and line placement, freehand diagrams, occasional overwrites, and visible reverse-side show-through.

## Recommendation

Do not do a broad recapture session yet. Build a human-reviewable glyph/ligature segmentation workbench first. Use that to determine which actual shapes and positional variants are missing, then collect only the specific gaps: rare letters, incomplete capitals, punctuation, technical symbols, and useful joined sequences.

## Validation

The local Phase 1 project bundle includes the original source inputs, full audit tool, regression tests, detailed report, sample manifest, character and pair coverage CSVs, eight contact sheets, and a self-contained searchable/replayable HTML atlas.

Local test command: python -m unittest discover -s tests -v

Result: **5 tests passed**.
