# Phase 2: simple review

The normal entry point is a deliberately minimal, full-screen review page modeled on the original `Handwriting Capture.html` experience.

## Start

From the project folder:

```bash
python tools/segmentation_server.py
```

The browser opens at <http://127.0.0.1:8765/>. If it does not, open that address manually. Stop the local server with `Ctrl+C`.

No extra Python packages, account, or internet connection are needed.

## What to do

One captured prompt appears at a time. Its suggested letter cuts are drawn in distinct colours; the same colours appear in the separated letter previews underneath.

- **Looks right:** accept the proposed cuts for that word.
- **Needs fixing:** flag that word so it can be corrected later.
- **Skip:** leave it unchanged and move on.
- **Back:** revisit the previous word.
- **Menu:** see progress or resume.

Every decision saves automatically before the next word loads. You can also use `Enter` for Looks right, `N` for Needs fixing, `S` for Skip, and `Backspace` for Back. Closing the browser does not lose decisions that have already saved; reopening the app resumes with the remaining unchecked words.

At the end, the page reports the number accepted, flagged and skipped. The flagged words can be reviewed as a separate pass.

## What the decisions mean

The automatic geometry proposals are only first-pass guesses. **Looks right** accepts the proposed cuts for all characters in that one prompt. **Needs fixing** leaves its proposals unaccepted and records the sample for later correction. Skipped samples remain untouched. This first pass quickly separates straightforward samples from difficult cursive joins and boundary cases; it does not claim to have solved every ligature or ambiguous stroke.

Annotations are saved to `data/annotations/glyph-annotations.json`. The source capture remains read-only.

## Optional advanced editor

The detailed editor is still available at <http://127.0.0.1:8765/advanced>. It exposes individual point ranges, glyph labels, ligatures, confidence values and metrics. Normal use does not require opening it.

## Validation

```bash
python tools/validate_glyph_annotations.py
python -m unittest discover -s tests -v
```
