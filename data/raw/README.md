# Raw source assets

This directory contains byte-for-byte copies of the user-supplied source material used for the Phase 1 audit.

- `handwriting-capture-2026-12-04-13-35.json`: original 159-sample stylus capture export.
- `Handwriting Capture.html`: original capture application.
- `Emulating handwriting indentation in print.md`: original Claude conversation export containing the design specification and capture discussion.
- `references/3960.jpg`, `references/3961.jpg`, `references/3962.jpg`: original paper-reference photographs.

Treat these files as immutable. Do not run cleanup, normalization, segmentation, or annotation directly against these originals. Derived and corrected data belongs under `data/processed/` or `data/annotations/` and must retain source sample IDs and transformation/version metadata.

SHA-256 hashes and byte sizes are listed in `docs/source-inventory.md`.
