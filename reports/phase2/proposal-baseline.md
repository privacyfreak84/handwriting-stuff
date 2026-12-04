# Phase 2 provisional segmentation baseline

**Status:** machine-generated starting proposals; none has been visually accepted.  
**Source capture:** `handwriting-capture-2026-12-04-13-35.json`  
**Source SHA-256:** `b61681fb4e57b5f9e028943e6001bef28a8e0f3e07ddb42bbc8c493e5a97d4cd`

## Aggregate proposal counts

| Measure | Result |
|---|---:|
| Source samples | 159 |
| Unique prompts | 80 |
| Provisional per-character annotations | 1078 |
| Point-range components | 2242 |
| Source points assigned to proposals | 107,388 / 107,733 (99.68%) |
| Points in prompt-space / unassigned x intervals | 345 |
| Character instances with no assigned range | 8 |

The proposal engine distributes prompt characters across the measured x-extent using simple character-width weights, then partitions each source stroke into contiguous point ranges based on x-coordinate. Source point indexes are preserved exactly. Existing human-reviewed point ranges are reserved when proposals are regenerated.

These counts describe the heuristic only. They are **not verified glyph coverage** and do not establish that every range visually contains the named character. Small dots, crossbars, loops, cursive returns and stray marks may be assigned to neighbouring characters. All generated annotations are marked `proposed`, source method `geometry-x-width`, and confidence `0.25`.

## Characters with no assigned range

- `mx90ef9v4tqtv` pass 1, character index 4: `,` received no points
- `mx90ef9v4tqtv` pass 1, character index 12: `l` received no points
- `mx90gw8hagbh5` pass 1, character index 6: `t` received no points
- `mx90gw8hagbh5` pass 1, character index 7: `o` received no points
- `mx90gw8hagbh5` pass 1, character index 8: `r` received no points
- `mx90mygpxypqn` pass 1, character index 4: `.` received no points
- `mx90tay8t9nfh` pass 2, character index 4: `,` received no points
- `mx90v2bo8tb9k` pass 2, character index 6: `,` received no points

## Files

- `proposal-baseline.csv`: per-sample proposed character and point assignment counts.
- `data/annotations/glyph-annotations.json`: the provisional sidecar opened by the workbench.

Human review remains the Phase 2 exit task: inspect each sample, correct ambiguous boundaries, preserve real joined sequences as ligatures where supported, accept only visually sound proposals, then generate a human-reviewed glyph coverage report.
