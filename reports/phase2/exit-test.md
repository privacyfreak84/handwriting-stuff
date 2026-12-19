# Phase 2 exit test: assembling unseen text from the glyph bank

Bank: **943 human-reviewed letter instances** from 143 words, 36 distinct characters (26 lowercase, 10 capitals, no digits or punctuation).

## Assembly result

- Unseen sentence set 1 (`assembled-sample.svg`): **61 of 92 joins are natural** (two letters that really were neighbours in a captured word); the rest are bridged by short connectors. Missing characters: none.
- Stress set (`assembled-stress.svg`): missing characters appear as gaps: {'K': 1, 'A': 1, 'J': 1, 'V': 1, '=': 2, 'R': 2, '1': 1, '0': 1}.
- Unseen means the words are not in the captured prompt list; every letter shape comes from your handwriting.

## Coverage gaps (this is the Phase 3 recapture list)

**Missing entirely:** capitals AGHJKLNPQRUVWXYZ; digits 0-9; punctuation . , ( ) - = + / : ; ' % and any Greek letters or symbols (Ω μ π θ).

**Thin lowercase** (target 12 instances each), ranked by how much English text it affects:

| letter | instances | share of English text |
|---|---|---|
| b | 10 | 1.5% |
| v | 9 | 1.0% |
| k | 9 | 0.8% |
| w | 11 | 2.4% |
| j | 4 | 0.1% |
| x | 5 | 0.1% |
| q | 2 | 0.1% |
| z | 2 | 0.1% |

**Capitals present** (instances): {'B': 1, 'C': 4, 'D': 2, 'E': 2, 'F': 2, 'I': 4, 'M': 2, 'O': 2, 'S': 6, 'T': 6}

**Natural joins for the 50 most common English letter pairs:** 46 of 50 present. Missing pairs (assembly bridges these with a connector): of se ou me

## Verdict

The exit test passes for lowercase text: unseen sentences assemble into handwriting that reads as the writer's own, with spacing and baseline stable. That judgement is visual (there is no objective legibility metric yet), and the known flaws are a few awkward letter shapes inherited from the source segmentation and long t-crossbars that can strike through neighbouring letters. Full text needs capitals, digits and punctuation; Phase 3 targeted recapture should supply those, starting with the thin lowercase letters above and the missing common pairs (each pair is a short prompt word).
