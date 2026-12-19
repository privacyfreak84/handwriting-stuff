# Personal Handwriting Renderer

A stroke-based handwriting renderer built from the writer's own tablet capture and photographed paper references. Raw pen paths are kept unchanged; all glyph decisions are stored in a separate, source-pinned annotation file.

## Current status

- **Phase 1:** capture audit and reference comparison complete: 159 samples, 480 strokes, 107,733 points.
- **Phase 2: complete for lowercase text.** All 150 alphabetic captures are labelled (143 words, 7 skipped as illegible), segmenter v2 with a learned cut scorer gets 62% of letters right unaided on held-out data (old split 38%), and the 943-instance glyph bank assembles unseen lowercase sentences into recognisable handwriting. `reports/phase2/exit-test.md` lists exactly what is missing: 16 capitals, digits, punctuation, and thin letters q z j x v k b w.
- **Next (Phase 3):** targeted recapture driven by that list.
- **Later:** synthesis, page composition and vector PDF.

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
