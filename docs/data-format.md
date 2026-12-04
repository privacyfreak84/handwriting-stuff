# Capture data format and provenance

## Supplied source files

| File | Role | Notes |
|---|---|---|
| `handwriting-capture-2026-12-04-13-35.json` | Raw stylus capture export | 159 samples, 80 unique prompts; 3.23 MB JSON |
| `Handwriting Capture.html` | Capture application | Records XP-Pen Deco Fun S pointer paths, calibrated coordinates, pressure, tilt, and elapsed time |
| `Emulating handwriting indentation in print.md` | Conversation + embedded design specification | Contains the complete `Handwriting Replica — Design Spec` content and capture history |
| `3961.jpg` | Paper reference | Introduction and classification page |
| `3962.jpg` | Paper reference | Failure of Electronic Materials page |
| `3960.jpg` | Paper reference | Other Failure Mechanisms page |

The three reference photos are each 1024 × 1448 px. The original design spec notes mild perspective and approximately ±10% uncertainty for dimensions inferred from the photos. The original inputs remain unchanged outside the derived analysis outputs.

## JSON structure

The export root contains:

- `exportedAt`: ISO-8601 export timestamp.
- `cal`: global calibration object containing origin (`ox`, `oy`), millimetres-per-pixel scales (`mmPerPxX`, `mmPerPxY`), four screen corner coordinates, viewport dimensions, device-pixel ratio, and calibration timestamp.
- `samples`: an ordered array of recorded prompt samples.

Each sample contains metadata (`id`, `prompt`, `pass`, `order`, `createdAt`, `device`, `units`, `pointerType`, `nStrokes`, `cal`, `synced`) and a `strokes` array. Each stroke is a semicolon-delimited string of comma-separated point tuples.

Point tuple order is exactly:

| Index | Field | Unit / meaning |
|---:|---|---|
| 0 | x | mm, calibrated tablet coordinate |
| 1 | y | mm, calibrated tablet coordinate |
| 2 | time | ms, elapsed event timestamp |
| 3 | pressure | 0–1, browser PointerEvent pressure |
| 4 | tiltX | degrees, browser PointerEvent tiltX |
| 5 | tiltY | degrees, browser PointerEvent tiltY |

The sample `units` literal is `mm,mm,ms,pressure0-1,tiltX,tiltY`. The capture application serialises each x/y point through `px2mm()` and stores three decimal places; pressure is stored to three decimal places; time and tilt are rounded to integers.

## Important interpretation notes

1. `nStrokes` counts pen-down-to-pen-up paths. It does not count letters. A single connected stroke can contain several letters, and one letter can contain multiple strokes.
2. `prompt` is the requested text. It is suitable for text-based coverage accounting, but the export has no automatic glyph-boundary annotation.
3. `pointerType` is written from the first stroke's pointer type. This export reports `pen` for all 159 samples.
4. Sample timestamps are ordered, but five samples have a non-zero first timestamp. For sample-local speed or animation, subtract the first recorded timestamp from all times in that sample before using them.
5. Consecutive points can share x/y while pressure and time change. Keep the raw points intact; any deduplication belongs in a derived rendering representation and must preserve pressure/time information where relevant.
6. Root calibration stores the full origin, corners, viewport, and device pixel ratio. Per-sample calibration objects retain only the x/y scale factors.
7. Raw data should be immutable. Normalisation, filtering, stroke simplification, segmentation, and annotation must produce derived artifacts with a recorded source sample ID and transformation version.

## Re-running the audit

From the repository root:

```bash
python tools/phase1_audit.py data/raw/handwriting-capture-2026-12-04-13-35.json --out reports/phase1
```

The script uses only the Python standard library and generates an audit report, CSV manifests, coverage summaries, and a self-contained HTML atlas.

