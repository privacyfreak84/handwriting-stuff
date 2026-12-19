# Segmenter v2 evaluation against hand-labelled gold boundaries

Gold: 34 labelled words (2 of 36 skipped as illegible), 242 letter boundaries, 55 delayed strokes
(`data/gold/gold-boundaries.json`, exported from `tools/gold_labeller.html`).
Gold words are split by sorted prompt into a **dev** half (even positions, used for all tuning and
cross-validation) and a **test** half (odd positions, scored once after tuning).

Boundary error = arc-length distance along the main pen path between predicted and gold cut, in x-heights.
"Letters correct" = both of a letter's boundaries within 0.7 x-height (about 2.8 mm for this writer).

## Held-out test half (17 words, 126 boundaries)

| Method | Letters correct | Boundaries within 0.7 xh | Median error | Delayed strokes |
|---|---|---|---|---|
| Old x-width proportional split | 38% | 46% | 0.73 xh | n/a |
| v2, hand-weighted valley costs | 50% | 56% | 0.59 xh | 85% |
| v2 + learned cut scorer (fit on dev only) | **55%** | **63%** | 0.52 xh | 85% |

## Findings

- The first v2 (cuts anywhere on y-extrema, strong width prior) scored **worse** than the old split on gold
  (median error 1.36 vs 0.82 xh). The gold labels sit at the bottoms (valleys) of the writing, at the
  baseline, where a letter body ends and the connecting upstroke begins. 92% of gold cuts are within 0.7 xh of a
  y-valley, and a word has about 1.9 valleys per needed cut.
- Candidates were therefore restricted to y-valleys plus pen-lift joins, and the DP chooses which valleys.
- Oracle: if the correct valleys were chosen, about 90% of letters would score as correct at 0.7 xh. A 0.35 xh
  tolerance tops out near 30% even for a perfect method, because manual clicks are not at the exact valley bottom
  (median 0.36 xh away), so 0.35 xh is not used as a headline metric.
- v2 picks the same valley as the human label about 66% of the time. The remaining gap is valley selection.
  A logistic cut scorer on 13 local pen features was no better than hand-tuned weights in leave-one-word-out
  CV on dev (52-56%) but helped on the held-out half (+5 points); with 17 words either way the difference is noisy.
- Descender-loop bottoms are decoy valleys; a below-baseline penalty is in place but gave little.
- Delayed strokes (i-dots, t-crossbars) are assigned correctly 85-91% of the time.

## Verdict

The accuracy gate for fully automatic segmentation is **not met** (roughly half of letters correct). v2 is a clear
improvement over the old split and a good starting point for review, since about 63% of its boundaries are already
right and every cut snaps to a real valley. The next step is a review tool that starts from v2's proposals and lets
the reviewer nudge cuts between candidate valleys; each correction also becomes new gold for retraining.

The shipped `data/models/cut_model.json` is fit on all gold words, so its score on the gold set is in-sample and
must not be quoted as accuracy; the table above is the honest estimate.

---

## Update: after reviewing all 150 alphabetic samples with the review UI

The review export (`data/gold/reviewed-boundaries.json`: 115 words, 97 corrected, 17 accepted unchanged, 5 skipped)
completes coverage: 143 labelled words, 7 skipped as illegible. 945 schema-valid annotations are producible from the
labels (`tools/boundaries_to_annotations.py`).

**Caveat on the reviewed labels:** they started from v2's proposals, so on genuinely ambiguous joins the reviewer may
have left the proposal in place (anchoring). Scores measured against them flatter v2. The gold labels were made from
scratch and are the honest yardstick.

| Evaluation | v2 letters correct | Boundaries within 0.7 xh | Old split letters correct |
|---|---|---|---|
| Earlier model (16 training words), reviewed words it never saw, 559 boundaries (anchored labels) | 61% | 68% | 38% |
| Grouped 5-fold CV by prompt on the 109-word pool (anchored labels, gold-test prompts excluded) | 67% | 73% | n/a |
| **Retrained on 109 reviewed+dev words, scored on the untouched gold test half (17 words, from-scratch labels)** | **62%** | **69%** | 38% |

Going from 16 to 109 training words moved the honest held-out score from 55% to 62% letters correct. Cross-validation
preferred model_weight 1.0 / width_weight 1.0 (differences between grid cells are a few points, i.e. noise-level); two
settings tried on the test half gave the same 62%, so the result is not sensitive to that choice. The ceiling for a
valley-based method is about 90%, so valley selection is still the gap, and gains from more labels are flattening.
The shipped `data/models/cut_model.json` is fit on all 143 labelled words (in-sample for those words).
