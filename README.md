# Personal Handwriting Renderer

A stroke-based handwriting renderer built from the writer's own tablet capture and photographed paper references. Raw pen paths are kept unchanged; all glyph decisions are stored in a separate, source-pinned annotation file.

## Current status

- **Phase 1:** capture audit and reference comparison complete: 159 samples, 480 strokes, 107,733 points.
- **Phase 2 (in progress, exit criteria not met):** the annotation schema, validator and review server are built and tested. The automatic letter-cut proposer is only a proportional x-width split (confidence 0.25). A first-pass review flagged 135 of 159 samples as needing fixes (24 approved). Segmenter v2 (`tools/segmenter_v2.py`) now cuts at real pen valleys and, on held-out hand-labelled gold, gets 55% of letters right versus 38% for the old split; that is a good starting point for review but not automatic quality. A review UI that starts from v2 proposals is built (`tools/review_ui.html`); next is reviewing all words with it and retraining; see [ROADMAP.md](ROADMAP.md) and `reports/phase2/segmenter-v2-eval.md`.
- **Later:** targeted recapture, synthesis, page composition and vector PDF.

## Start here

Requires Python 3.10 or newer. No extra packages or account are needed.

1. Open a terminal in this folder.
2. Run:

   ```bash
   python tools/segmentation_server.py
   ```
3. A browser tab opens. Press **Start checking**.
4. For each word, press **Looks right**, **Needs fixing**, or **Skip**. That's all. The next word loads automatically and decisions save as you go.

The review page is designed to resemble the original capture app: one large sample, a small set of obvious controls, and no editing panels.

### If the browser does not open

Go to <http://127.0.0.1:8765/>.

### Stop the app

Press `Ctrl+C` in the terminal.

## Project checks

Run the tests:

```bash
python -m unittest discover -s tests -v
```

Validate the saved annotation data:

```bash
python tools/validate_glyph_annotations.py
```

The annotation file is `data/annotations/glyph-annotations.json`. The original capture in `data/raw/` is never changed.

## Optional advanced editor

The older point-range editor is still available at <http://127.0.0.1:8765/advanced> for detailed manual correction. You do not need it for the normal review flow.
