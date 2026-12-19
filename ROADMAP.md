# Roadmap

**Project status:** Phase 1 complete; Phase 2 in progress. Annotation infrastructure is done, but the segmentation engine does not yet work well enough (135/159 samples flagged in first-pass review).  
**Last reviewed:** 2026-12-04

## Goal

Build a personal handwriting renderer from the supplied paper references and digitiser capture. The renderer composes actual pen paths into irregular, context-aware writing and exports physically sized vector PDFs. A future plotter/G-code backend should reuse the same vector scene.

## Phase 0 — Foundation and source preservation: complete

- [x] Initialize the project and record the design target.
- [x] Preserve the original stylus capture export, capture HTML, Claude conversation export, and three paper-reference photographs under `data/raw/`.
- [x] Record original file sizes and SHA-256 hashes in `docs/source-inventory.md`.
- [x] Document the point schema and interpretation constraints in `docs/data-format.md`.
- [x] Extract the original design brief into `docs/design-spec.md`.

## Phase 1 — Capture audit and reference comparison: complete

- [x] Validate sample IDs, prompt/pass counts, stroke counts, point tuples, timestamps, coordinate ranges, and sensor fields.
- [x] Audit the calibration metadata and the independent X/Y millimetre scaling.
- [x] Inspect pressure, tilt, point spacing, duplicate XY points, and stroke boundaries.
- [x] Create a per-sample manifest, character coverage, adjacent-pair coverage, and eight contact sheets.
- [x] Build a self-contained searchable HTML atlas with sample inspection and stroke replay.
- [x] Compare the tablet capture with all three paper-reference photographs and the design brief.
- [x] Resolve the stale digit-coverage note and identify specific remaining gaps.

**Deliverables:** `reports/phase1/data-audit.md`, `sample-manifest.csv`, `character-coverage.csv`, `pair-coverage.csv`, `coverage-summary.json`, eight contact sheets, and `atlas.html` (generated locally; ignored by Git because it embeds all points).

## Phase 2 — Stroke segmentation and glyph bank

**Purpose:** turn the existing word-level paths into reusable handwriting material without losing natural joins. This review comes before any broad recollection, so additional capture requests can be exact.

- [x] Define a canonical glyph/ligature annotation schema with point provenance, physical metrics, word position and validation.
- [x] Build a minimal, one-sample-at-a-time review screen modeled on the original capture app; it saves each decision automatically.
- [x] Generate provisional character cuts from prompt text (x-proportional baseline only; fails on long or looped cursive words).
- [x] Hand-label a gold set (34 words, 242 boundaries, `data/gold/gold-boundaries.json`) and score every segmenter against it (`tools/gold_eval.py`; dev/test split).
- [x] Segmenter v2 (`tools/segmenter_v2.py`: candidate valleys from pen geometry, learned cut scorer, DP alignment to the prompt, delayed-stroke assignment). Held-out gold half: 62% of letters correct (old split: 38%). Full automation gate not met, so review stays in the loop; see `reports/phase2/segmenter-v2-eval.md`.
- [x] Review UI v2 (`tools/review_ui.html`, built by `tools/build_review_ui.py`): v2 proposals, draggable markers that snap to candidate valleys (Shift = free), click-to-reassign dots, words ordered by model confidence, autosave, export/import. Exports feed `tools/boundaries_to_annotations.py` (schema-valid annotations).
- [x] Review all 150 alphabetic-prompt samples with the UI (143 labelled, 7 skipped as illegible), retrain the cut scorer on the corrected labels and re-measure on the held-out gold half (55% to 62%).
- [x] Exit test: glyph bank (`tools/glyph_bank.py`, 943 instances), text assembler with natural-join selection (`tools/assemble_text.py`), coverage report and SVG samples (`tools/exit_test.py`, `reports/phase2/exit-test.md`).
- [x] Review boundaries, dots, crossbars and stray marks; natural connected sequences are preserved as neighbour links in the bank (46 of the 50 most common English letter pairs have a natural join).
- [x] Word-position (initial, medial, final) is recorded per instance and used in selection. Capital and speed-related variants are not labelled yet.
- [x] Keep annotations and corrections separate from the immutable raw export.

**Exit criteria (met for lowercase text; capitals, digits and punctuation are Phase 3):** a corrected glyph/ligature bank can assemble short unseen text from the current captures, with a glyph-level coverage report that exposes exact deficiencies. A quick whole-word approval is only first-pass triage; flagged cursive and boundary cases still require correction.

## Phase 3 — Targeted capture augmentation

**Purpose:** fill only the specific gaps revealed by glyph-level inspection, keeping the user's time cost low.

- [ ] Data-driven starting list from `reports/phase2/exit-test.md`: thin lowercase (q 2, z 2, j 4, x 5, v 9, k 9, b 10, w 11 instances), 16 missing capitals (A G H J K L N P Q R U V W X Y Z), all digits and punctuation, and the pairs of/se/ou/me.
- [ ] Design a targeted prompt set for rare lowercase letters, weak word-position variants, incomplete capitals, punctuation, digits needing better shape coverage, mathematical notation, Greek letters, units and circuit symbols.
- [ ] Capture multiple natural repetitions and, where useful, deliberate ordinary-speed and faster-writing examples.
- [ ] Include the missing second sample for Ex- Cu, Al only if that prompt remains useful.
- [ ] Re-run the audit and record dataset versions and source provenance.

Do not recollect digits broadly: all ten are already present in prompt text. Text presence still needs glyph-level confirmation.

**Exit criteria:** enough diverse examples for the first glyph bank and held-out paragraph test. Full alphabet and technical-symbol coverage can remain a later expansion.

## Phase 4 — Handwriting synthesis

- [ ] Tokenize text and infer context for word position, neighbours, punctuation and technical notation.
- [ ] Implement documented contextual letterform substitutions and frequencies.
- [ ] Select among captured glyph and ligature variants.
- [ ] Add correlated variation at page, line, word, glyph and stroke levels.
- [ ] Model baseline drift, slant, size, spacing, line-end compression and fatigue.
- [ ] Add seeded randomness and avoid repeated identical shapes where alternatives exist.

## Phase 5 — Page composition and vector PDF

- [ ] Set up physical millimetre coordinates, starting with unruled A4.
- [ ] Compose headings, paragraphs, lists, captions, page breaks and diagrams.
- [ ] Model drifting margins, line pitch, local tilt, crowded line endings and list indents.
- [ ] Add optional corrections/overwrites as controlled document features.
- [ ] Export print-ready vector PDF and preview images.

## Phase 6 — Blind test and print validation

- [ ] Recreate the photographed Introduction passage without using a captured sample of the full passage.
- [ ] Compare against `3961.jpg` for letter shape, page proportions, joins, spacing and density.
- [ ] Compare the diagrams against `3962.jpg` and `3960.jpg` after text is stable.
- [ ] Print proofs and measure physical scale, line width, color, margins and duplex alignment.
- [ ] Tune from evidence and log every parameter change.

## Phase 7 — Physical reproduction and plotter adapter

- [ ] Test real duplex show-through with the target printer and paper.
- [ ] Reuse the shared vector scene for G-code pen-up/down paths.
- [ ] Calibrate machine coordinates, page registration, pen lift, speed and pressure.
- [ ] Investigate indentation as a separate mechanical experiment; PDF printing cannot create physical pressure grooves.

## Phase 1 findings that shape the next phase

- 159 samples, 80 prompts, 480 strokes, 107,733 points; zero structural errors.
- All samples report pen input from an XP-Pen Deco Fun S.
- 79 prompts have two repetitions; `Ex- Cu, Al` has only one.
- Every digit 0–9 is present in prompt text, contradicting the older design-spec gap note.
- Rare lowercase letters and capitals have thin text coverage; mathematical and circuit symbol coverage is essentially absent.
- Stroke boundaries are pen-down/pen-up units, not glyph boundaries; joined handwriting needs human-reviewed segmentation.
- A tiny isolated mark in `Insulators` pass 1 should be reviewed as an annotation candidate, while preserving raw data.
- The tablet data has pressure, tilt, timing and calibrated coordinates; physical x-height needs glyph-level baselines before scaling decisions.
- The photographed pages provide page layout, headings, diagrams, ink roles and show-through that are not encoded in the word-level tablet captures.

## Stable design decisions

- Use real recorded strokes as the foundation, not a conventional typeface.
- Keep raw data immutable; all cleanup and annotations are versioned derivatives.
- Preserve contextual joins rather than breaking every character into isolated pieces.
- Make variation smooth and correlated, not independent per-character jitter.
- Use one shared physical-coordinate vector representation for PDF and future G-code.
- PDF is the first output target; plotter hardware must not block the first renderer.
