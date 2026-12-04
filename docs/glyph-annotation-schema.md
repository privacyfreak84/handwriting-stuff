# Glyph annotation sidecar schema

**Schema:** `1.0.0` · **Sidecar:** `data/annotations/glyph-annotations.json`

The sidecar stores reviewed interpretations of captured pen paths. It never copies, edits, simplifies or reorders raw points. Each component identifies a source `sample_id`, `stroke_index`, `start_point` and `end_point`. Point indexes are zero-based and both endpoints are inclusive.

## Document fields

| Field | Meaning |
|---|---|
| `schema_version` | Annotation format version (`1.0.0`) |
| `dataset.capture_file` | Exact source capture basename |
| `dataset.sha256` | SHA-256 of the source capture bytes |
| `dataset.exported_at` | Source export timestamp |
| `dataset.sample_count` | Number of source samples pinned |
| `revision` | Monotonically increasing save revision |
| `updated_at` | UTC time of last successful save |
| `annotations` | Glyph, ligature, mark and artifact records |
| `sample_reviews` | One status and notes record per sample |

## Annotation fields

- `id`: unique stable annotation ID.
- `sample_id`: exact source sample ID.
- `text`: character or represented sequence, such as `a`, `th`, `ing`, `comma` or `stray-dot`.
- `kind`: `glyph`, `ligature`, `mark` or `artifact`.
- `case`: `lower`, `upper`, `mixed` or `none`.
- `word_position`: `initial`, `medial`, `final`, `isolated` or `unknown`.
- `variant`: optional human label distinguishing observed forms, such as `tall-s` or `fast-2`.
- `tempo_tags`: descriptive tags such as `ordinary`, `fast`, `slow`, `line-end` or `speed-decay`.
- `confidence`: finite number from 0 to 1.
- `review_status`: `proposed` or `reviewed`.
- `source_method`: `manual`, `geometry-x-width` or `human-reviewed`.
- `components`: one or more inclusive source point ranges. Components may refer to different pen-down strokes.
- `metrics`: optional physical millimetre measurements.
- `notes`: optional visual inspection notes.

Example component:

```json
{"stroke_index":1,"start_point":24,"end_point":67}
```

Several components in one annotation group separate pen lifts into one glyph. Separate annotations may use disjoint ranges from one connected source stroke. Ranges cannot overlap because that would assign the same pen points to multiple glyphs.

Optional `metrics` keys are `baseline_y_mm`, `x_height_mm`, `ascender_mm` and `descender_mm`. All must be finite numbers; height/depth fields must be positive. Baseline y may be any finite coordinate.

## Provisional segmentation

The proposal engine uses prompt character widths and recorded x-coordinates to draft one annotation per character. These are explicitly tagged `review_status: proposed`, `source_method: geometry-x-width`, `confidence: 0.25` and `tempo_tags: ["auto-proposed"]`. This alignment is a starting guess. Visually inspect boundaries, joins, dots, crossbars and stray marks before accepting a proposal. Accepting it changes its source method to `human-reviewed`; editing it also records human review.

## Sample review

Each source sample has exactly one review object:

```json
{"sample_id":"source-id","status":"in_progress","notes":"Review the first small mark."}
```

Status is `unreviewed`, `in_progress` or `reviewed`.

## Integrity rules

1. The pinned SHA-256 must match the exact raw capture file.
2. Every sample ID, stroke index and point range must exist in that source.
3. Ranges satisfy `0 <= start_point <= end_point < point_count`.
4. Annotation IDs and review sample IDs are unique.
5. Ranges on a given sample/stroke cannot overlap.
6. Confidence, metrics, labels, tags and enumerations must have their documented types and values.
7. Every source sample must have one review record.

A changed source export requires a new annotation sidecar. The validator intentionally rejects old point indexes against new source bytes.


## Simple review tracking

Each sample review may include `quick_review`: `good` means the user approved all proposed cuts for that sample, `needs_fix` means the sample was flagged for later correction, and `null`/missing means no decision has been made. This is a coarse whole-sample triage marker; it does not replace detailed ligature and boundary review.
