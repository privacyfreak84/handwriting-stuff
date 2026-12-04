# Roadmap

**Project status:** Phase 1 complete; ready for targeted augmentation and glyph segmentation  
**Last reviewed:** 2026-12-04

## End goal

Create a handwriting renderer from the supplied paper references and digitiser capture. It should compose irregular, context-aware handwriting as vector strokes, then export a physically sized PDF for printing. The vector scene should also be reusable by a future plotter/G-code output adapter.

The first demonstrator will recreate the text of the photographed Introduction page using stroke material captured from other prompts. That gives us a held-out, end-to-end test rather than simply replaying a captured word.

## Ground truth and current inventory

### Paper references

Three photographs were supplied:

- 3961.jpg: Introduction and classification of electronic materials.
- 3962.jpg: Failure of electronic materials and a circular failure-mechanism diagram.
- 3960.jpg: Other failure mechanisms, a cross-section sketch, and a dielectric-breakdown sketch.

They show the target page style: unruled A4 sheets; blue body writing and diagrams; thin black headings; large, nearly upright, half-joined handwriting; loose line alignment and spacing; occasional touching or compressed words; overwrites; and visible reverse-side writing.

### Capture data

The supplied JSON export reports:

| Measure | Current value |
| --- | ---: |
| Samples | 159 |
| Unique prompts | 80 |
| Strokes | 480 |
| Pen points | 107,733 |
| Samples reporting pointer type 'pen' | 159 / 159 |
| Prompts with two passes | 79 / 80 |
| Prompts with one sample | Ex- Cu, Al |

Each point is stored as six values: x, y, elapsed time, pressure, tiltX, tiltY. The declared units are mm, mm, ms, pressure 0–1, tiltX, tiltY. The original paths and metadata must be kept intact.

### Target handwriting rules already documented

The design specification describes, among other traits:

- x-height around 3.5–4 mm; ascenders around 7 mm; descenders around 3.5–4 mm.
- Near-upright slant, usually 0–6 degrees right; half-joined runs of roughly 2–5 letters.
- Body ink around #4D5E91 as a starting blue, approximately 0.45–0.5 mm; headings in near-black at roughly 0.25 mm.
- Strong contextual forms: v written as u; p often f-like; x often n-like; word-final r z-like; tall looped s at word edges; shifted i/j ticks; occasional capital-sized c.
- Page, line, word, and letter variation must be correlated and smooth, not independent random jitter.
- A4 page composition includes drifting margins, line tilt, baseline wobble, uneven line pitch, word spacing, line-end compression, mixed list indents, headings, diagrams, and occasional overwrites.

These values are starting measurements from three photographs. They should be treated as configurable estimates and validated against printed proofs.

---

## Phases

### Phase 0 — Project baseline and source preservation

**Purpose:** make the project reproducible and keep the original evidence safe.

- [x] Initialize this repository with a README and roadmap.
- [x] Add the full design specification as a clean, versioned document under docs/.
- [ ] Add the capture HTML, raw JSON export, and three reference photographs to a clearly labelled raw-assets area.
- [x] Record provenance, export date, calibration metadata, and checksums.
- [ ] Establish a Python project, test runner, formatting rules, and a small command-line entry point.

**Exit criteria:** a fresh checkout contains the design target and exact source inputs; raw captures are never edited in place.

### Phase 1 — Data audit and reference comparison

**Purpose:** understand exactly what the 159 captures contain before attempting to build letters from them.

- [x] Validate JSON structure, sample IDs, prompt/pass counts, stroke counts, point counts, and coordinate ranges.
- [x] Verify calibration and coordinate transforms, including x/y scale differences and sample-level calibration metadata.
- [x] Inspect pressure, tilt, timestamps, point spacing, duplicate points, and stroke boundaries. Preserve raw measurements; apply any cleanup only to derived copies.
- [x] Build eight contact sheets and a self-contained searchable viewer for every captured sample, with stroke replay and metadata.
- [ ] Compare representative tablet-written forms with the three paper photographs: size, slant, joins, letter shapes, spacing, and speed-related distortion.
- [x] Identify missing or weakly represented characters, word positions, punctuation, ligatures, and symbols from prompt text.
- [x] Conclude that broad recapture is not justified yet; retain targeted gaps for Phase 2 after glyph-level review.

**Exit criteria:** met. See reports/phase1/data-audit.md, the sample manifest, coverage CSVs, eight contact sheets and self-contained HTML atlas. Five regression tests pass.

### Phase 2 — Capture augmentation, only where justified

**Purpose:** fill gaps exposed by Phase 1 while keeping the user's time cost low.

- [ ] Design a targeted prompt set for underrepresented letters, capitals, digits, punctuation, mathematical notation, and common joined sequences.
- [ ] Capture multiple natural repetitions and, where useful, ordinary-speed and faster-writing examples.
- [ ] Include the missing second sample for 'Ex- Cu, Al' if it remains useful.
- [ ] Re-run the Phase 1 audit and record dataset versions.

**Exit criteria:** enough diverse examples for the first glyph bank and held-out paragraph test. Full alphabet/technical-symbol coverage can remain a later expansion.

### Phase 3 — Stroke segmentation and labelled glyph bank

**Purpose:** turn word-level paths into reusable handwriting material without losing cursive joins.

- [ ] Define a canonical stroke/glyph schema with physical units, baseline, x-height, ascender/descender metrics, word position, and source provenance.
- [ ] Build a segmentation workbench that displays a captured word and lets us mark glyph boundaries, split connected paths, group multiple strokes into one glyph, and preserve joined pairs.
- [ ] Use prompt text and geometry to propose boundaries, but require visual review for ambiguous connected writing.
- [ ] Build reusable samples for isolated forms and common joins/ligatures such as th, ti, in, ng, al, er, ch, and st.
- [ ] Label contextual variants: word-start, medial, word-final, capitals, and fast/compact forms.
- [ ] Keep all annotations separate from the immutable raw export.

**Exit criteria:** a reviewed glyph/ligature bank can assemble a short unseen sentence while retaining real stroke geometry.

### Phase 4 — Handwriting synthesis engine

**Purpose:** assemble new words from the labelled paths and introduce controlled natural variation.

- [ ] Build text tokenisation and context analysis for word position, letter neighbours, punctuation, and technical notation.
- [ ] Implement the documented handwriting substitutions and contextual form frequencies.
- [ ] Select among real captured variants; preserve joined sequences where they exist.
- [ ] Apply smooth correlated variation at page, line, word, glyph, and stroke levels.
- [ ] Model word spacing, baseline drift, local slant, size changes, line-end compression, and fatigue.
- [ ] Add seeded randomness: the same seed must reproduce the same page; a new seed should create a fresh but coherent page.
- [ ] Prevent exact path reuse for repeated glyphs on the same page where alternatives exist.
- [ ] Keep pressure/tilt in the vector model for future machine output. The initial PDF renderer should use the design spec's mostly even line width and word-level darkness variation.

**Exit criteria:** the engine can generate a readable, unseen paragraph from captured material, with repeatable seeds and no obvious mechanical repetition.

### Phase 5 — Page composition and vector PDF output

**Purpose:** make the generated handwriting behave like a complete handwritten page, not text laid out in a font.

- [ ] Create a physical page coordinate system in millimetres, starting with unruled A4.
- [ ] Compose headings, paragraphs, numbered lists, example lines, captions, and page breaks.
- [ ] Add diagram primitives: ruled boxes/straight segments, imperfect freehand curves, arrows, labels, and captions.
- [ ] Implement the reference layout habits: drifting margins, variable line angle/pitch, bobbing words, crowded right edges, and inconsistent list indents.
- [ ] Add sparse in-place overwrites, stray ticks, and other documented marks with explicit controls.
- [ ] Render vector paths to PDF at exact physical scale; include PNG previews for review.
- [ ] Keep the document input structured so content and visual layout can be edited independently.

**Exit criteria:** a multi-section A4 document can be exported as a print-ready vector PDF with selectable/revisable source content.

### Phase 6 — Blind test, visual tuning, and print validation

**Purpose:** compare generated output with the real paper references and adjust the model using evidence.

- [ ] Generate the photographed Introduction text without using a captured copy of that whole passage.
- [ ] Compare the generated page with 3961.jpg for proportions, shapes, joins, line behaviour, density, and page composition.
- [ ] Review failure-mechanism and diagram examples against 3962.jpg and 3960.jpg after the text renderer is stable.
- [ ] Print test pages and measure actual line width, colour, scale, margins, and duplex alignment.
- [ ] Tune the blue and black swatches against the real pens under ordinary room lighting.
- [ ] Record each review, parameter change, and before/after output.

**Exit criteria:** the user approves the printed proof for handwriting resemblance, legibility, and physical page layout.

### Phase 7 — Physical effects and plotter adapter

**Purpose:** reuse the same stroke scene for the eventual physical-writing workflow.

- [ ] Test real duplex show-through using the target paper and printer; keep it a printer/paper calibration concern.
- [ ] Add a G-code backend that maps the same vector paths to plotter coordinates and pen-up/down commands.
- [ ] Calibrate machine coordinates, page registration, pen lift, speed, and pressure independently from the PDF renderer.
- [ ] Map captured pressure to machine behaviour only after the hardware can reproduce it reliably.
- [ ] Investigate indentation/back-side ridges as a separate mechanical experiment; ordinary PDF printing cannot create real pressure grooves.

**Exit criteria:** a validated plotter output backend reuses the same handwriting and layout model without duplicating the synthesis engine.

---

## First implementation sequence

Do the work in this order:

1. Phase 0: bring the design spec and source assets into the repository.
2. Phase 1: build the capture-data auditor and visual atlas.
3. Phase 1: compare tablet writing against the paper references and publish the coverage report.
4. Phase 2: collect only the specific missing material identified by that report.
5. Phase 3: build the first segmentation/annotation workbench.
6. Phase 3: create the first reviewed glyph and ligature bank.
7. Phase 4: generate the held-out Introduction paragraph.
8. Phase 5: compose and export its first A4 PDF.
9. Phase 6: compare, print, review, and tune.
10. Expand document structures and add the plotter backend later.

## Design decisions to keep stable

- **Stroke-based representation:** the core model stores pen paths, not only letter outlines or a conventional font file.
- **Shared vector intermediate:** PDF and future G-code outputs consume the same physical-coordinate stroke scene.
- **Immutable source data:** all normalisation, segmentation, and corrections produce derived files.
- **Human-reviewed segmentation:** automated cuts can suggest boundaries; ambiguous cursive joins need a reviewable annotation step.
- **Correlated randomness:** variation drifts smoothly across neighbouring letters and words.
- **Held-out validation:** the Introduction passage is used for end-to-end testing, not as captured source material.
- **PDF first:** do not block the first printed prototype on plotter hardware.

## Open questions to resolve during the relevant phase

- Exact pen model and tip size used for the paper photographs.
- Target printer type and ink formulation.
- Whether later documents need ruled notebook/register layouts in addition to unruled A4.
- Which mathematical and circuit symbols are required for the first useful document set.
- How much of the photographed page texture should come from real duplex printing versus optional visual simulation.


## Phase 1 findings

- 159 samples, 80 prompts, 480 strokes and 107,733 points; zero structural errors.
- Every sample reports pen input from the XP-Pen Deco Fun S.
- 79 prompts have two repetitions; Ex- Cu, Al has one.
- Every digit 0–9 appears in prompt text, correcting a stale note in the earlier design spec.
- Rare lowercase letters and capitals have thin coverage; mathematical and circuit symbols are largely absent.
- Pen-down/pen-up strokes are not equivalent to glyph boundaries. Human-reviewed segmentation is required.
- One tiny isolated mark in Insulators pass 1 is flagged for review; raw capture remains unchanged.
- Tablet paths include pressure, tilt, timing and calibrated millimetre coordinates. Physical x-height requires glyph-level baseline measurement.
- The photographs supply page layout, black headings, blue body writing/diagrams and paper show-through that are absent from word-level tablet captures.
