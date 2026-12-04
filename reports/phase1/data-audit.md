# Phase 1: capture data audit

**Source file:** `handwriting-capture-2026-12-04-13-35.json`  
**SHA-256:** `b61681fb4e57b5f9e028943e6001bef28a8e0f3e07ddb42bbc8c493e5a97d4cd`  
**Export timestamp:** `2026-12-04T13:35:13.066Z`  
**Audit generated:** `2026-12-04T14:08:42+00:00`

## Executive result

- **159 samples** from **80 unique prompts**.
- **480 strokes** containing **107,733 pen points**.
- **0 structural/data-validation errors** detected.
- **1 pointer type(s):** pen: 159.
- All samples use the same recorded device: XP-Pen Deco Fun S (159).

## Inventory

| Metric | Result |
|---|---:|
| Samples | 159 |
| Unique prompts | 80 |
| Prompt repetition | 79 prompts × 2; 1 prompt × 1 |
| Strokes | 480 |
| Points | 107,733 |
| Mean points / sample | 677.6 |
| Median points / sample | 649 |
| Points / sample range | 307–1563 |
| Strokes / sample | 3.02 mean; 1–11 range |
| Points / stroke | 62 median; 2–1447 range |
| Maximum sample writing duration | 12.78 s |

## Data integrity and schema checks

- Sample IDs are unique: **yes** (159/159 unique).
- `nStrokes` agrees with the number of stored stroke strings: **yes**.
- Each point decodes to six numeric fields: **yes**.
- No backward-moving within-stroke timestamps: **yes**.
- Stroke timestamps remain ordered across pen lifts: **yes**.
- Synced flag: 159 true, 0 false.
- Points outside nominal 160.02 × 101.6 mm tablet area: **0**.
- Adjacent points with identical x/y: **14,994/107,253 (14.0%)**. These have been preserved; they can represent pauses or pressure changes and should not be deleted from the source.
- Adjacent timestamps are strictly increasing: **yes**; observed interval range 2–678 ms, median 4 ms.
- First timestamp is non-zero in 5 samples. The longest absolute timestamp is 19855 ms, while the maximum first-to-last duration is 12.78 s. For synthesis, subtract each sample's first timestamp before deriving timing or speed.

**No structural validation errors were found.**

### Visually confirmed tiny isolated marks

- `Insulators` pass 1: isolated stroke box 0.084 × 0.096 mm, approximately 61.1 mm from the remaining strokes. Likely accidental contact/stray mark; preserve in raw data and mark as an annotation candidate rather than deleting it.

## Calibration and coordinate range

- Global calibration: `mmPerPxX=0.100879435`, `mmPerPxY=0.115399907`.
- X/Y scale ratio: **0.874** (independent per-axis scaling was applied by the capture page).
- Calibration viewport: `[1600, 900]`; device pixel ratio `1.2`.
- Calibrated active area in capture code: 160.02 × 101.6 mm.
- Recorded path extents: X **18.495–141.567 mm** (123.072 mm span); Y **20.339–77.847 mm** (57.508 mm span).
- Each sample repeats the same X/Y scale factors. The raw point coordinates are already converted to millimetres relative to the calibrated top-left origin; the per-sample calibration object stores scale factors, while the full origin/corner/viewport metadata is at the export root.
- The recorded paths occupy a subset of the tablet area. That is expected for a prompt-based capture and is not evidence of a clipping error.

## Sensor channels

| Channel | Min | Median | 95th percentile | Max |
|---|---:|---:|---:|---:|
| x | 18.495 | 50.188 | 77.761 | 141.567 |
| y | 20.339 | 52.747 | 63.807 | 77.847 |
| t_ms | 0.000 | 1547.000 | 6164.200 | 19855.000 |
| pressure | 0.000 | 0.372 | 0.572 | 1.000 |
| tilt_x | 0.000 | 14.000 | 17.000 | 20.000 |
| tilt_y | 0.000 | 2.000 | 7.000 | 14.000 |

- Pressure values exactly 0: 2 points (0.002%); exactly 1: 4 (0.004%).
- Tilt values are recorded as integer-valued channels in this export. The audit confirms their range, but does not independently establish how accurately the driver reports physical stylus tilt.
- Point timestamps are relative to the first pen-down of each sample. Time spacing and pressure should be preserved in the source model, even if the first PDF renderer eventually uses constant-width strokes.

## Prompt and character coverage

Coverage below is derived from the literal prompt text, not from automatic glyph segmentation. A prompt containing a character proves that the writer was asked to write it; it does not prove the character can already be cut out as a reusable glyph.

### Character positions

| Letter | Prompts containing it | Start | Middle | End | Total occurrences | Uppercase occurrences |
|---|---:|---:|---:|---:|---:|---:|
| a | 34 | 3 | 32 | 1 | 36 | 1 |
| b | 7 | 4 | 3 | 1 | 8 | 1 |
| c | 26 | 10 | 19 | 4 | 33 | 3 |
| d | 18 | 4 | 13 | 2 | 19 | 1 |
| e | 41 | 3 | 37 | 11 | 51 | 2 |
| f | 7 | 6 | 1 | 0 | 7 | 1 |
| g | 12 | 3 | 5 | 4 | 12 | 0 |
| h | 14 | 4 | 9 | 3 | 16 | 0 |
| i | 40 | 5 | 42 | 0 | 47 | 2 |
| j | 2 | 2 | 0 | 0 | 2 | 0 |
| k | 5 | 0 | 4 | 1 | 5 | 0 |
| l | 23 | 3 | 17 | 4 | 24 | 0 |
| m | 13 | 4 | 8 | 1 | 13 | 1 |
| n | 27 | 0 | 20 | 11 | 31 | 0 |
| o | 34 | 3 | 36 | 1 | 40 | 1 |
| p | 13 | 6 | 8 | 2 | 16 | 0 |
| q | 1 | 1 | 0 | 0 | 1 | 0 |
| r | 34 | 4 | 30 | 6 | 40 | 0 |
| s | 34 | 10 | 14 | 16 | 40 | 3 |
| t | 35 | 3 | 32 | 5 | 40 | 3 |
| u | 18 | 0 | 17 | 1 | 18 | 0 |
| v | 5 | 3 | 2 | 0 | 5 | 0 |
| w | 6 | 2 | 2 | 2 | 6 | 0 |
| x | 4 | 0 | 3 | 1 | 4 | 0 |
| y | 8 | 0 | 2 | 6 | 8 | 0 |
| z | 1 | 0 | 1 | 0 | 1 | 0 |

### Digits and punctuation

- Digit prompts present: `0` (1 unique prompt(s), 1 occurrence(s)), `1` (1 unique prompt(s), 1 occurrence(s)), `2` (1 unique prompt(s), 1 occurrence(s)), `3` (1 unique prompt(s), 1 occurrence(s)), `4` (1 unique prompt(s), 1 occurrence(s)), `5` (1 unique prompt(s), 1 occurrence(s)), `6` (1 unique prompt(s), 1 occurrence(s)), `7` (1 unique prompt(s), 1 occurrence(s)), `8` (1 unique prompt(s), 1 occurrence(s)), `9` (1 unique prompt(s), 1 occurrence(s)).
- Punctuation characters in prompts: `(` × 2, `)` × 2, `,` × 3, `-` × 1, `.` × 6.
- Observed uppercase letters in the prompts: `A` × 1, `B` × 1, `C` × 3, `D` × 1, `E` × 2, `F` × 1, `I` × 2, `M` × 1, `O` × 1, `S` × 3, `T` × 3.

### Most frequent adjacent letter pairs

| Pair | Occurrences | Unique prompts |
|---|---:|---:|
| on | 13 | 13 |
| at | 12 | 12 |
| er | 11 | 11 |
| ic | 11 | 11 |
| ti | 9 | 9 |
| co | 8 | 8 |
| in | 8 | 8 |
| re | 8 | 7 |
| si | 7 | 7 |
| to | 7 | 7 |
| ct | 6 | 6 |
| or | 6 | 6 |
| ro | 6 | 6 |
| th | 6 | 6 |
| al | 5 | 5 |
| en | 5 | 5 |
| es | 5 | 5 |
| he | 5 | 5 |
| io | 5 | 5 |
| it | 5 | 5 |
| la | 5 | 5 |
| st | 5 | 5 |
| su | 5 | 5 |
| ce | 4 | 4 |
| de | 4 | 4 |

## Comparison with the three paper references

The three reference photographs are 1024 × 1448 pixels and show unruled A4-style pages. The exported design specification states that images have mild perspective and that physical measurements derived from them should be treated as approximately ±10%.

| Reference | Visible content and style evidence |
|---|---|
| `3961.jpg` | Black 'Introduction' and 'Classification of Electronic Materials' headings; blue prose and numbered classification list; blue example lines and hand-drawn circles/arrows; clear faint reverse-side writing. |
| `3962.jpg` | Black 'Failure of Electronic Materials' heading; blue prose and numbered failure types; a blue four-node cycle diagram around a central label; faint mirrored writing from the reverse. |
| `3960.jpg` | Black 'Other Failure Mechanisms' heading; blue numbered technical text; ruler-like cross-section and layered dielectric sketches with freehand labels/arrows; page content continues on the reverse pair. |

### Comparison findings

- The reference pages use separate visual treatments for headings (thin dark ink) and body/diagrams (blue). The capture dataset records pen paths but does not encode the black-versus-blue role; that will need to be assigned by document structure in the renderer.
- The paper writing is page-composed: heading positions, paragraph lines, list indents, line-end crowding, diagrams, labels and corrections are visible in the photos. Word-level tablet captures cannot teach the page layout by themselves; the photographs and written design spec remain the ground truth for those features.
- The reference hand is described in the spec as half-joined runs of roughly 2–5 letters with near-upright slant. Tablet samples include connected words and multiple pen lifts, but the stroke boundaries are not character boundaries. Manual or reviewable glyph segmentation will be required.
- The spec's target x-height is 3.5–4 mm. Captured prompt bounding boxes are whole-word extents (median width 31.1 mm, median height 10.3 mm), so these bounds must not be treated as x-height. We need glyph-level baselines and x-height annotation before a fair physical-scale comparison.
- As a preliminary scale signal, single-word samples have a median occupied width of 4.78 mm per textual letter (word-only; excludes inter-word spaces). The photographed-page spec estimates 3.2 mm per character including spaces, so tablet writing may be larger/wider. These measures are not directly equivalent; do not apply a global scale correction until glyph baselines and x-height are measured.
- The lowercase-only prompt `move` has bounding-box heights of 5.6 and 6.7 mm in its two repetitions. Since it has no obvious ascender or descender, this is a useful x-height candidate; it is above the paper spec's 3.5–4 mm target and should be checked in the annotation viewer before any rescaling.
- The spec records real reverse-side show-through. The capture dataset contains no paper/ink appearance measurements, so show-through must be calibrated from the photos/physical print tests separately.

## Capture limitations and gaps

1. **Only two repetitions per prompt.** 79 prompts have two samples; `Ex- Cu, Al` has one. This is useful for variation examples but far short of the spec's target of 8–10 variants per letter per word position.
2. **Prompt labels are words/phrases, not segmented glyphs.** Strokes combine several letters, and dots/ticks may be separate strokes. Do not interpret stroke count as letter count.
3. **Character coverage is uneven.** Rare letters such as `q`, `z`, `j`, `x`, `v`, and `k` have very few textual examples; upper-case samples are sparse and only a subset of capitals appear.
4. **Technical notation is largely absent.** Current prompt symbols are limited to punctuation such as period, comma, parentheses and hyphen. Maths operators, Greek letters, units and circuit symbols remain uncovered.
5. **Only one writing style/speed is represented.** The reference spec itself asks for fast-versus-careful examples; the current export does not explicitly label tempo or writing mode.
6. **No paper/ruled-page capture.** Tablet paths are on a digital canvas. The paper references remain necessary to model line layout and ruled-paper behaviour.

### Spec reconciliation

The older design-spec gap list says digits `0, 6, 7, 8, 9` are missing. That note predates this capture export. The present dataset has a prompt `0 6 7 8 9` plus `1. 2. 3. 4. 5.`, so **all digits 0–9 are now represented in prompt text**. This resolves textual digit presence, but not variation depth or glyph segmentation.
The spec also calls for more capital variants and symbol coverage; those gaps remain.

## Phase 1 conclusion

The export is structurally sound and technically rich: pen input, calibrated millimetre positions, pressure, tilt, timing, stroke order and two repetitions for nearly every prompt are present. It is ready for visual inspection and annotation tooling.

The next blocker is not data corruption. It is **representation and coverage**: the engine needs reviewable segmentation of joined word paths into glyphs/ligatures, plus targeted additional examples only after the atlas and per-letter review identify exact gaps.

### Generated artifacts

- `sample-manifest.csv`: one row per sample with physical bounding box and sensor ranges.
- `character-coverage.csv`: text-derived letter counts and start/middle/end positions.
- `pair-coverage.csv`: adjacent text bigram coverage.
- `atlas.html`: self-contained searchable sample viewer with large inspect/replay view. Generated locally because it embeds the raw capture paths.
