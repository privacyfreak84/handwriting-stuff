# Handwriting Replica: design specification

> Source: the complete design-spec content embedded in the supplied Claude conversation export. Original document date: 16 November 2026. The three source photographs are `3960.jpg`, `3961.jpg`, and `3962.jpg`.
>
> Measurement caveat from the source: image measurements assume a 210 mm page width, and mild perspective means dimensions should be treated as approximately ±10%. `Must`, `Should`, and `Open` retain the priority meanings used in the original specification.

## Purpose and sources

This spec describes the writer's handwriting closely enough to build a replica that keeps every irregularity: the goal is pages a reader takes for the writer's normal notes, not tidied handwriting.

- **Source:** three phone photos of A4 notes on *Failure of Electronic Materials* (pages titled "Introduction", "Failure of Electronic Materials", "Other Failure Mechanisms"). Pages 2 and 3 are the front and back of one sheet.
- **Measurements:** millimetres assume the photographed sheet is 210 mm wide. Photos have mild perspective, so treat sizes as ±10%.
- **Wording:** *Must* = a trait readers will notice if missing. *Should* = adds realism. *Open* = not visible in these samples; see the last section.

## Page setup and layout

The pages are plain unruled white A4, written on both sides, with almost no right margin and lines that are never quite parallel.

| Property | Measured value | Rule |
| --- | --- | --- |
| Paper | Unruled white A4, loose sheets, both sides used | Must |
| Heading position | Flush left, about 8–12 mm from the left edge, about 30–35 mm from the top | Should |
| Left margin (prose) | 7–12 mm, no margin line; start point jitters about ±3 mm line to line | Must |
| Right margin | Effectively none: lines end 0–15 mm from the edge | Must |
| Characters per full line | 55–60, about 3.2 mm per character including spaces | Should |
| Line pitch, same paragraph | 12–15 mm | Must |
| Line pitch, between list items | 15–18 mm | Should |
| Gap before a heading or around a diagram | 25–40 mm | Should |
| Line tilt | Each line differs from the page average by up to ±2°; measured −2.6° to +2.9° | Must |

- **No wrapping discipline:** when the last word doesn't fit, it is squeezed and runs into the edge rather than moving down ("resistance" on the Oxidation line). Must.
- **Sentence per line:** a new sentence inside a paragraph often starts on a fresh line at the left margin ("They are used…", "Over time…"). No first-line indents. Must.
- **List indents drift:** item numbers sit 15–35 mm in, and the indent wanders from item to item; on the Other Failure Mechanisms page it creeps left from about 17 mm to 4 mm. Continuation lines go back to roughly where the number sits, not to the item text. Must.
- **Example lines:** "Ex-" lines sit under their item, pushed 30–60 mm in, roughly centred under the item text. Should.

## Pens and ink

Two pens are used: a medium blue for all body text and diagrams, and a thinner black pen for headings only.

| | Body pen | Heading pen |
| --- | --- | --- |
| Colour | Medium-dark royal blue | Black |
| Starting colour value | about #4D5E91 (photo, corrected for grey paper) | near-black |
| Line width | about 0.45–0.5 mm, even along the stroke | about half the blue, roughly 0.25 mm |
| Character | Saturated, even line; looks like a gel pen | Fine-liner look |
| Used for | Prose, lists, labels, diagrams | Page and section headings only |

- **The colour value is only a starting point.** Phone cameras wash blues out. Print a strip of swatches around it next to a line from the real pen and pick by eye under classroom tube light. Must.
- **No thick–thin modulation:** line width does not change with stroke direction. Must.
- **Darkness varies by word:** some words come out heavier ("Dielectric Breakdown" in item 2), and overwritten letters are clearly darker. Flat, identical darkness everywhere is a tell. Must.
- **Show-through is part of the writer's real pages.** On the two-sided sheet, the reverse writing shows as a mirrored, softened, almost neutral grey image, 6–11% darker than the paper (front ink is about 55% darker). Printed two-sided pages need the same ghosting; see the printing notes. Must.
- **Open:** confirm the exact pen (gel vs ballpoint, tip size). Ballpoint skips and blobs aren't visible in these photos.

## Global writing traits

The hand is large, nearly upright, half-joined and uneven: words are readable in context, but many letters are ambiguous on their own, and that ambiguity must survive.

| Trait | Measured / observed | Rule |
| --- | --- | --- |
| x-height | 3.5–4 mm (large) | Must |
| Ascender top | about 7 mm above the baseline | Should |
| Descender depth | 3.5–4 mm below the baseline | Should |
| Letters spanning both ways (f, tall s, p) | up to about 10 mm in total | Should |
| Slant | Near upright; dominant lean 0–6° to the right, changing from section to section | Must |
| Joining | Half-joined: runs of 2–5 joined letters, then a lift | Must |
| Word spacing | Usually 4–6 mm, ranging from 0 (words touching) to about 12 mm | Must |
| Line-end speed | Letters lose shape towards the end of long words and lines | Must |

- **Words bob:** within one line, words sit up to about 1 mm above or below each other, and letters inside a word ride up and down too.
- **Touching words:** spaces sometimes vanish, giving "muchheat", "Breakdownpath", "andcooling". Roughly one join like this every few lines.
- **Mixed letter sizes:** capital-sized C and S appear mid-sentence and mid-word. Word endings shrink or swell.
- **Wide-spaced capitals:** acronyms and formulae are spread out letter by letter: "E S D", "I C s", "Ba Ti O₃".
- **Speed decay:** "-ing" collapses to something like "iŋ"; "ct" collapses so "Electronic" reads "Elitronic"; endings like "-nect" smear into one stroke.
- **Common joined runs:** th, ti, ion, ing, al, er, ch.

## Letterform catalogue

The most distinctive letters are v (written as u), p (looks like f), x (looks like n), word-final r (z-like), the two forms of s, and capital F (drawn like E); get these right before anything else.

### Lowercase

| Letter | Forms seen | Reads like | Examples |
| --- | --- | --- | --- |
| a | Closed round a; sometimes its right stem rises tall | d | "along" → "dong", "an" → "dn" |
| b | Looped ascender; at a word end it can close up like s | s | "job" → "jos" |
| c | Small and open; at word start often capital-sized (see C) | ( | "a Conductor", "Cracks" |
| d | Looped ascender curling back to the left | ∂ | "sudden", "solder" |
| e | Small loop; sometimes left open | c | "repeated", "due" |
| f | Loops above and below the line | — | "of", "fail", "factors" |
| g | Open descender loop, sometimes a straight tail | — | "gaps", "voltage" |
| h | Tall looped ascender; first stroke hooks at line ends | — | "high", "heat" |
| i, j | Dot replaced by a short tick (´, ˇ or ˘), often shifted right over the next letter | — | "Dielectric", "circuit", "joints" |
| k | Looped ascender with a curled arm | lk | "spark", "Breakdown" |
| l | Tall loop or plain stick | — | "metal", "full" |
| m, n | Rounded arches; n vanishes in "-ng" endings | — | "conducting" → "conductiy" |
| o | Small and round; at word start can gain a tail | a, Q | "over" → "auer" |
| p | Lead-in stroke rises above the x-height, so the letter looks like f | f, l | "phones" → "fhones", "properties" → "froferties", "packaging" → "lackaging" |
| r | Mid-word: short, v-like. Word end: z-like (r rotunda). Word start: long lead-in from below | v, z, ɹ | "current" → "cwrrent", "insulator", "or", "radiation" |
| s | Two forms: tall looped s (like ſ or ß) at word start and end; small print s mostly mid-word | f, ß | "atoms", "others", "static", "used" → "ufed" |
| t | Short crossbar, often joined to the next letter; st forms one unit | — | "static", "starts" |
| u | Plain cup | — | "much" |
| v | Written as u, always | u | "move" → "moue", "voltage" → "uoltage", "devices" → "deuices" |
| w | u plus an extra stroke | un, uu | "Breakdown" → "Breakdoun", "low" → "lou" |
| x | Two back-to-back curves | n, r | "Ex-" → "En-", "oxidation" → "onidation" |
| y | Straight or looped tail | — | "suddenly", "density" |

### Uppercase

| Letter | Form | Reads like | Examples |
| --- | --- | --- | --- |
| B | Open-bottomed, double-bowled | ß, 8 | "Breakdown", "BaTiO₃" → "8aTiO₃" |
| C | Large open curve, like a tall bracket | ( | "Classification", "Ceramics" → "(eramics" |
| D | Printed D; in acronyms the bowl flattens | Ð | "Dielectric", "ESD" |
| E | Printed three-bar E | — | "Electromigration", "ESD" |
| F | Drawn with a bottom bar, so it looks like E | E | "Failure" → "Eailure", "Fatigue" → "Eatigue" |
| I | Bars top and bottom; sometimes a looped cursive I | J | "ICs", "Iron", "Insulators" |
| M | A big m with rounded humps | m | "Mechanical", "Metal" |
| O | Can gain a tail | Q | "Over" → "Quer" |
| S | Tall, often oversized | — | "Semiconductors", "Store" |
| T | Curved top that flows into the next letter | — | "Thermal", "They", "This" |
| A, G, H, L | Plain printed forms | — | "AL", "Ge", "Hillock" |

### Digits, punctuation and symbols

- **Digits seen:** 1 (single stroke), 2, 3, 4, 5. Subscripts are small and dropped (O₃). Superscripts are small and raised (e⁻).
- **List markers:** number + mid-dot "2·" is most common, but "4-" and "1." appear on the same page. Must.
- **Term dash:** "Electromigration- metal" (hyphen touching the term) and "Oxidation - a thin" (spaced) are both used, mixed on one page. Must.
- **Comma:** a short vertical tick at the baseline, often dipping below; sometimes with a stray dot so it looks like ";", sometimes hooked high like a small r ("time ,these"). Must.
- **Full stop:** a firm dot, sometimes raised to mid-height.
- **Parentheses:** tall and slightly curved, hugging the word: "(voids)", "(Cu/AL)".
- **Chemistry:** element symbols in caps with odd casing ("AL" for Al), spaced out.

## Context rules

Several letters change shape depending on where they sit in a word or line, so a generator must choose each glyph from context, not from a fixed font. The percentages are rough estimates from three pages; refine them with more samples.

| # | Context | Behaviour | Estimated rate |
| --- | --- | --- | --- |
| 1 | v anywhere | Written as u | about 100% |
| 2 | p anywhere | f-like silhouette, with a lead-in above the x-height | about 90% |
| 3 | s at the start or end of a word | Tall looped form | about 80% |
| 4 | s in the middle of a word | Small print form; otherwise the tall form | about 60% small |
| 5 | r at the end of a word | z-like rotunda form | about 90% |
| 6 | r in the middle of a word | Short, v-like | most |
| 7 | Word starting with c | Capital-form C, wherever it sits in the sentence | about 50% |
| 8 | "-ing" ending | n merges away, leaving something like "iŋ" | most, worse at line ends |
| 9 | "ct" | c collapses into the t | about 50% |
| 10 | "al" | a's stem rises, so the pair reads like d | occasional |
| 11 | i or j | Tick instead of a dot, shifted 0.5–2 letters right | most |
| 12 | Last word on a line | Squeezed up to about 30% narrower instead of wrapping | when near the edge |

- **Capitals are inconsistent.** Sentence starts and list terms are usually capitalised ("Thermal", "Electrical"), but not always ("magnetic Materials", "major types"). Words starting with C or S pick up capitals mid-sentence ("a Conductor", "Store charge"). Diagram labels flip between "Metal plate" and "metal atoms". Must.
- **The same word is never written the same way twice.** "Dielectric" appears four times with visibly different i-ticks, endings and widths. Must.

## Headings, lists and diagrams

Headings switch to the thin black pen and a loopier, more joined style. Diagrams mix ruler-straight lines with freehand curves, in the blue pen.

### Headings

- Black pen, about the same height as body text or slightly larger, lighter and more cursive than the body.
- Title Case ("Other Failure Mechanisms", "Classification of Electronic Materials"). No underline, numbering or colon.
- Flush left; may drift slightly up or down across the width.
- Sub-headings inside a section stay in blue and end with a hyphen, with an inconsistent capital: "major types of failure-".

### Lists

- Numbered 1–5, with marker styles mixed (see the catalogue).
- Pattern: number, marker, capitalised term, hyphen, short definition, full stop that is sometimes missing.
- Example lines ("Ex- Cu, AL") go on their own line, indented and roughly centred under the item.

### Diagrams

| Element | How it is drawn | Rule |
| --- | --- | --- |
| Straight lines, boxes | Ruler-drawn; at corners lines overshoot or stop 1–3 mm short | Must |
| Curves, ellipses | Freehand; ellipses lopsided, with the ends overlapping where they close | Must |
| Long arrows | Ruler-straight shaft, open V head from two short, slightly unequal strokes | Must |
| Cycle arrows | Freehand curves, often double-headed | Should |
| Labels | Body hand at about 85% size, placed to the right or below, often with a bracketed note: "(bump)", "(gap)", "(+)" | Must |
| Caption | Centred under the diagram, not underlined: "Dielectric Breakdown" | Should |
| Size and position | About 120–150 mm wide, roughly centred | Should |

- **Diagram layouts seen:** a cross-section bar with a notch and a bump; a layered box (plates and dielectric) with a zigzag path; a four-node cycle around a central rounded box.

## Corrections and mistakes

Mistakes are fixed by writing over the wrong letters in place, never by striking through. Each page shows 2–4 of these darker, blotchy overwrites.

- **Overwrites seen:** "(voids)", "Electrostatic", "repeated" (nearly illegible), "batteries", "damages", and the final s of "Materials" in a black heading.
- **What one looks like:** the right letters drawn on top of the wrong ones, offset by about 0.2–0.5 mm. The overlap leaves a darker, thicker, slightly smeared patch one to four letters long. Must.
- **Where they land:** mostly in the middle or end of longer words, at random across the page, including headings. Should.
- **Small marks:** an occasional stray tick or caret above a word (above "fail"), and stray dots near words. Up to one per page. Should.
- **Never:** neat strike-throughs, correction fluid, or a whole word rewritten after a crossing-out. None appear in the samples.

## Variation model

Variation has to be layered (page, line, word, letter) and smooth. Neighbouring letters drift together, as a real hand does; independent random jitter per letter produces a ransom-note look.

| Level | Parameter | Range |
| --- | --- | --- |
| Page | Mean slant | 0–6° right |
| Page | Mean x-height | 3.4–4.1 mm |
| Page | Mean line pitch | 12–15 mm |
| Line | Tilt around the page mean | ±2° |
| Line | Start position | ±3 mm |
| Line | Baseline bow (sag or hump) | up to about 1 mm |
| Line | Pitch to the next line | ±1.5 mm |
| Word | Vertical offset | ±0.7 mm |
| Word | Size | ±8% |
| Word | Slant | ±3° around the line |
| Word | Space before the word | median 5 mm; about 5% near 0; about 5% over 9 mm |
| Word | Ink darkness | ±10% |
| Letter | Size | ±10% |
| Letter | Baseline offset | ±0.4 mm |
| Letter | Shape wobble at stroke control points | 0.1–0.3 mm |

- **No identical glyphs, ever.** Two copies of the same letter on a page must never share geometry. Must.
- **Smooth noise:** drive size, slant and baseline with slowly varying noise along the line (a random walk or Perlin-style noise), then add a little per-letter noise on top. Must.
- **Fatigue gradient:** wobble and squeezing rise towards the end of each line and after about the 7th letter of long words. Must.
- **Choose letter forms from context:** pick variants using the context rules, with randomness inside each rule. Should.
- **If building from samples instead of a stroke model:** collect at least 8–10 variants of each letter for each position (start, middle, end of word), plus the common joined pairs (th, ti, in, ng, al, er, ch, st). Should.

## Tells to avoid and printing notes

The output fails if it looks tidier than the writer does: neat lines, readable v's and p's, and identical letters give it away faster than missing indentation.

### Tells to avoid

- [ ] No repeated identical letters or words anywhere on a page
- [ ] Lines not parallel; left edge ragged; no neat wrapping at the right edge
- [ ] Word spacing uneven, including some touching words
- [ ] Signature letters kept: v as u, p like f, x like n, z-like final r, tall s, E-like F
- [ ] i and j carry ticks, not round dots
- [ ] Headings in thin black, body in blue
- [ ] Ink darkness varies, with 2–4 overwrites per page
- [ ] Diagram corners overshoot; ellipses lopsided; open V arrowheads
- [ ] Two-sided sheets show mirrored ghosting

### Printing

- **Printer:** inkjet with dye ink, "plain paper – high quality" setting. Avoid laser: toner has a gloss and doesn't show through. Must.
- **Paper:** the same pack of unruled A4 used for the reference notes. The reference sheets show strong ghosting, so they are fairly thin. Must.
- **Two-sided pages:** print both sides when real notes would be written on both. Check the ghost against a real sheet: target 6–11% darker than the paper, close to neutral grey. Must.
- **Edge limit:** most printers can't print within about 3–5 mm of the paper edge, but the writer's lines run to 0–15 mm from the right edge. Clamp the layout at the printer's limit and let the squeezing rule do the rest. Must.
- **Colour:** set the blue from a printed swatch strip compared against the writer's pen, not from the photo value. Headings print from the black cartridge. Must.
- **Resolution:** render strokes as vectors, or at 600 dpi or more, and print at 100% scale with "fit to page" off. Should.
- **Accepted gap:** printed pages carry no pen indentation. Per the earlier discussion, this is unlikely to be checked.

## Gaps and what to collect next

The three pages cover lowercase prose well but say almost nothing about maths, most capitals, half the digits, or ruled paper, all of which ECE assignments need.

| Missing | Why it matters |
| --- | --- |
| Lowercase q, z | Rare, but they will appear |
| Capitals J K N P Q R U V W X Y Z (and more examples of A G H L) | Names, units, sentence starts |
| Digits 0, 6, 7, 8, 9 | Every numerical answer |
| = + − × ÷ / ^ √, fractions, exponents | Equations and working |
| Greek and units: Ω μ ρ ε σ λ θ °C mV kHz | ECE content |
| Circuit symbols: resistor, capacitor, ground, source, diode | Circuit diagrams |
| Equation layout (stacked fractions, aligned working, boxed answers) | Numericals |
| Ruled-paper behaviour (on or between the lines, margin use) | If any assignments are on ruled sheets |
| Question and answer framing ("Q1.", "Ans-", dates, name block, page numbers) | Assignment pages |
| Fast vs careful writing | All three samples are one tempo |

- [ ] One or two pages of a real numerical assignment written at normal speed, with working and units
- [ ] One page with a circuit diagram and labels
- [ ] One page on ruled paper, if any assignments use it
- [ ] A scanned copy of one page (flatbed or a scanner app at the highest setting) for exact colour and size
- [ ] A photo of the pen itself, or its name and tip size

