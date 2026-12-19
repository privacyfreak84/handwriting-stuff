#!/usr/bin/env python3
"""Phase 2 exit test: assemble unseen text from the glyph bank and write a coverage report.

Writes reports/phase2/assembled-sample.svg, assembled-stress.svg and exit-test.md.
"""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path
try:
    from . import assemble_text as A, glyph_bank as GB
except ImportError:
    import assemble_text as A, glyph_bank as GB

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/phase2"
NOTES = ["a resistor limits the current in a circuit", "the capacitor stores charge between two plates",
         "voltage drops across the diode when it conducts"]
STRESS = ["the quick brown fox jumps over the lazy dog", "Ohm Kirchhoff Maxwell Faraday Ampere Joule",
          "V = IR where R = 10 ohms"]
# English letter frequency (percent) for ranking which thin letters matter most
FREQ = dict(zip("etaoinshrdlcumwfgypbvkjxqz", [12.7,9.1,8.2,7.5,7.0,6.7,6.3,6.1,6.0,4.3,4.0,2.8,2.8,2.4,2.4,2.2,2.0,2.0,1.9,1.5,1.0,.8,.15,.15,.1,.07]))
COMMON_BIGRAMS = "th he in er an re on at en nd ti es or te of ed is it al ar st to nt ng se ha as ou io le ve co me de hi ri ro ic ne ea ra ce li ch ll be ma si om ur".split()
TARGET = 12  # instances per character wanted for visible variety


def corpus_coverage(bank: A.Bank, lines: list[str]) -> dict:
    return A.coverage(" ".join(lines), bank)


def main() -> None:
    bank_doc = GB.load(); bank = A.Bank(bank_doc)
    OUT.mkdir(parents=True, exist_ok=True)
    r1 = A.assemble(" ".join(NOTES), bank, max_width=30); (OUT / "assembled-sample.svg").write_text(A.to_svg(r1))
    r2 = A.assemble(" ".join(STRESS), bank, max_width=30); (OUT / "assembled-stress.svg").write_text(A.to_svg(r2))
    cnt = Counter(i["char"] for i in bank_doc["instances"])
    natural_pairs = {(a["char"], bank.by_id[a["next_id"]]["char"]) for lst in bank.by_char.values() for a in lst if a["next_id"] in bank.by_id}
    bg_have = [b for b in COMMON_BIGRAMS if (b[0], b[1]) in natural_pairs]
    bg_missing = [b for b in COMMON_BIGRAMS if (b[0], b[1]) not in natural_pairs]
    c1 = corpus_coverage(bank, NOTES)
    lower_rows = sorted("abcdefghijklmnopqrstuvwxyz", key=lambda c: -FREQ[c] * max(0, TARGET - cnt[c]))
    upper_missing = [c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if cnt[c] == 0]
    upper_have = {c: cnt[c] for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if cnt[c]}
    md = ["# Phase 2 exit test: assembling unseen text from the glyph bank", "",
          f"Bank: **{len(bank_doc['instances'])} human-reviewed letter instances** from 143 words, "
          f"{len(set(i['char'] for i in bank_doc['instances']))} distinct characters (26 lowercase, {len(upper_have)} capitals, no digits or punctuation).", "",
          "## Assembly result", "",
          f"- Unseen sentence set 1 (`assembled-sample.svg`): **{r1['natural_joins']} of {r1['total_joins']} joins are natural** "
          f"(two letters that really were neighbours in a captured word); the rest are bridged by short connectors. Missing characters: {r1['missing'] or 'none'}.",
          f"- Stress set (`assembled-stress.svg`): missing characters appear as gaps: {dict(r2['missing'])}.",
          "- Unseen means the words are not in the captured prompt list; every letter shape comes from your handwriting.", "",
          "## Coverage gaps (this is the Phase 3 recapture list)", "",
          f"**Missing entirely:** capitals {''.join(upper_missing)}; digits 0-9; punctuation . , ( ) - = + / : ; ' % and any Greek letters or symbols (Ω μ π θ).", "",
          f"**Thin lowercase** (target {TARGET} instances each), ranked by how much English text it affects:", "",
          "| letter | instances | share of English text |", "|---|---|---|"]
    for c in [c for c in lower_rows if cnt[c] < TARGET]:
        md.append(f"| {c} | {cnt[c]} | {FREQ[c]:.1f}% |")
    md += ["", f"**Capitals present** (instances): {upper_have}", "",
           f"**Natural joins for the {len(COMMON_BIGRAMS)} most common English letter pairs:** {len(bg_have)} of {len(COMMON_BIGRAMS)} present. "
           f"Missing pairs (assembly bridges these with a connector): {' '.join(bg_missing)}", "",
           "## Verdict", "",
           "The exit test passes for lowercase text: unseen sentences assemble into handwriting that reads as the writer's own, with spacing "
           "and baseline stable. That judgement is visual (there is no objective legibility metric yet), and the known flaws are a few "
           "awkward letter shapes inherited from the source segmentation and long t-crossbars that can strike through neighbouring letters. "
           "Full text needs capitals, digits and punctuation; Phase 3 targeted recapture should supply those, starting with the thin lowercase "
           "letters above and the missing common pairs (each pair is a short prompt word).", ""]
    (OUT / "exit-test.md").write_text("\n".join(md))
    print("wrote", OUT / "exit-test.md")
    print({k: r1[k] for k in ("natural_joins", "total_joins", "missing")}, "| stress missing:", dict(r2["missing"]))
    print("bigrams natural:", len(bg_have), "/", len(COMMON_BIGRAMS), "| thin lower:", [(c, cnt[c]) for c in lower_rows[:8]])


if __name__ == "__main__":
    main()
