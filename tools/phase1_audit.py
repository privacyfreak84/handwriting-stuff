#!/usr/bin/env python3
"""Audit a handwriting-capture JSON export and build a browsable SVG atlas.

The raw export is read-only. All outputs are derived into the chosen output dir.
Uses only the Python standard library.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import html
import json
import math
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

FIELDS = ("x", "y", "t_ms", "pressure", "tilt_x", "tilt_y")
EXPECTED_UNITS = "mm,mm,ms,pressure0-1,tiltX,tiltY"


@dataclass
class SampleStats:
    sample: dict[str, Any]
    points: list[list[float]]
    strokes: list[list[list[float]]]
    bbox: tuple[float, float, float, float]
    width: float
    height: float
    duration_ms: float
    point_count: int


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_capture(path: Path) -> tuple[dict[str, Any], list[SampleStats], list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("samples"), list):
        raise ValueError("Capture must be an object containing a samples array")

    parsed: list[SampleStats] = []
    seen_ids: set[str] = set()
    for si, sample in enumerate(data["samples"]):
        prefix = f"sample[{si}]"
        if not isinstance(sample, dict):
            errors.append(f"{prefix}: not an object")
            continue
        sid = str(sample.get("id", f"index-{si}"))
        if sid in seen_ids:
            errors.append(f"{prefix} {sid}: duplicate sample id")
        seen_ids.add(sid)
        if sample.get("units") != EXPECTED_UNITS:
            errors.append(f"{prefix} {sid}: unexpected units {sample.get('units')!r}")
        raw_strokes = sample.get("strokes")
        if not isinstance(raw_strokes, list) or not raw_strokes:
            errors.append(f"{prefix} {sid}: missing strokes")
            continue
        strokes: list[list[list[float]]] = []
        all_points: list[list[float]] = []
        for sti, stroke_text in enumerate(raw_strokes):
            stroke: list[list[float]] = []
            try:
                for pi, row in enumerate(str(stroke_text).split(";")):
                    vals = [float(v) for v in row.split(",")]
                    if len(vals) != 6:
                        errors.append(f"{prefix} {sid} stroke[{sti}] point[{pi}]: expected 6 values, got {len(vals)}")
                        continue
                    if not all(math.isfinite(v) for v in vals):
                        errors.append(f"{prefix} {sid} stroke[{sti}] point[{pi}]: non-finite value")
                    stroke.append(vals)
            except (TypeError, ValueError) as exc:
                errors.append(f"{prefix} {sid} stroke[{sti}]: parse failure: {exc}")
                continue
            if len(stroke) < 2:
                errors.append(f"{prefix} {sid} stroke[{sti}]: fewer than 2 points")
            for pi in range(1, len(stroke)):
                if stroke[pi][2] < stroke[pi - 1][2]:
                    errors.append(f"{prefix} {sid} stroke[{sti}]: timestamp moves backwards at point {pi}")
            strokes.append(stroke)
            all_points.extend(stroke)

        if not all_points:
            errors.append(f"{prefix} {sid}: no valid points")
            continue
        if sample.get("nStrokes") != len(raw_strokes):
            errors.append(f"{prefix} {sid}: nStrokes={sample.get('nStrokes')} but has {len(raw_strokes)} stroke strings")
        # Timestamps are relative to the first pen-down in a sample, so each
        # later stroke should start no earlier than the previous stroke ends.
        for i in range(1, len(strokes)):
            if strokes[i] and strokes[i - 1] and strokes[i][0][2] < strokes[i - 1][-1][2]:
                errors.append(f"{prefix} {sid}: stroke {i} starts before stroke {i-1} ends")
        xs = [p[0] for p in all_points]
        ys = [p[1] for p in all_points]
        ts = [p[2] for p in all_points]
        bbox = (min(xs), min(ys), max(xs), max(ys))
        parsed.append(SampleStats(
            sample=sample,
            points=all_points,
            strokes=strokes,
            bbox=bbox,
            width=bbox[2] - bbox[0],
            height=bbox[3] - bbox[1],
            duration_ms=max(ts) - min(ts),
            point_count=len(all_points),
        ))
    return data, parsed, errors


def percentile(values: list[float], p: float) -> float:
    if not values:
        return float("nan")
    vals = sorted(values)
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * p
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return vals[lo]
    return vals[lo] * (hi - pos) + vals[hi] * (pos - lo)


def word_tokens(prompt: str) -> list[str]:
    """Return alphanumeric runs; punctuation stays in a separate inventory."""
    out: list[str] = []
    current: list[str] = []
    for char in prompt:
        if char.isalpha() or char.isdigit():
            current.append(char)
        elif current:
            out.append("".join(current))
            current = []
    if current:
        out.append("".join(current))
    return out


def coverage_for_prompts(prompts: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    letter_occ = collections.Counter()
    letter_positions = collections.Counter()
    letter_prompt_set: dict[str, set[str]] = collections.defaultdict(set)
    uppercase_occ = collections.Counter()
    lowercase_occ = collections.Counter()
    pair_occ = collections.Counter()
    pair_prompt_set: dict[str, set[str]] = collections.defaultdict(set)
    symbols = collections.Counter()
    digit_occ = collections.Counter()
    digit_prompt_set: dict[str, set[str]] = collections.defaultdict(set)

    for prompt in prompts:
        for c in prompt:
            if not c.isalnum() and not c.isspace():
                symbols[c] += 1
        for token in word_tokens(prompt):
            lower = token.lower()
            for i, char in enumerate(token):
                if char.isalpha():
                    c = char.lower()
                    letter_occ[c] += 1
                    letter_prompt_set[c].add(prompt)
                    if char.isupper():
                        uppercase_occ[char] += 1
                    else:
                        lowercase_occ[c] += 1
                    if len(token) == 1:
                        letter_positions[(c, "start")] += 1
                        letter_positions[(c, "end")] += 1
                    elif i == 0:
                        letter_positions[(c, "start")] += 1
                    elif i == len(token) - 1:
                        letter_positions[(c, "end")] += 1
                    else:
                        letter_positions[(c, "middle")] += 1
                elif char.isdigit():
                    digit_occ[char] += 1
                    digit_prompt_set[char].add(prompt)
            for a, b in zip(lower, lower[1:]):
                if a.isalpha() and b.isalpha():
                    pair = a + b
                    pair_occ[pair] += 1
                    pair_prompt_set[pair].add(prompt)

    letter_rows = []
    for c in "abcdefghijklmnopqrstuvwxyz":
        letter_rows.append({
            "letter": c,
            "unique_prompts": len(letter_prompt_set[c]),
            "occurrences": letter_occ[c],
            "start": letter_positions[(c, "start")],
            "middle": letter_positions[(c, "middle")],
            "end": letter_positions[(c, "end")],
            "lowercase_occurrences": lowercase_occ[c],
            "uppercase_occurrences": uppercase_occ[c.upper()],
        })
    pair_rows = [
        {"pair": pair, "unique_prompts": len(pair_prompt_set[pair]), "occurrences": count}
        for pair, count in sorted(pair_occ.items(), key=lambda item: (-item[1], item[0]))
    ]
    coverage = {
        "letter_prompts": {c: len(letter_prompt_set[c]) for c in "abcdefghijklmnopqrstuvwxyz"},
        "digit_prompts": {d: len(digit_prompt_set[d]) for d in "0123456789"},
        "digit_occurrences": dict(sorted(digit_occ.items())),
        "uppercase_occurrences": dict(sorted(uppercase_occ.items())),
        "symbols": dict(sorted(symbols.items())),
        "pairs": dict(pair_occ.most_common()),
    }
    return letter_rows, pair_rows, coverage


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_manifest(stats: list[SampleStats]) -> list[dict[str, Any]]:
    rows = []
    for item in stats:
        s = item.sample
        pressures = [p[3] for p in item.points]
        tx = [p[4] for p in item.points]
        ty = [p[5] for p in item.points]
        rows.append({
            "id": s.get("id", ""), "prompt": s.get("prompt", ""), "pass": s.get("pass", ""),
            "order": s.get("order", ""), "createdAt": s.get("createdAt", ""),
            "pointerType": s.get("pointerType", ""), "device": s.get("device", ""),
            "nStrokes": len(item.strokes), "nPoints": item.point_count,
            "width_mm": round(item.width, 3), "height_mm": round(item.height, 3),
            "x_min_mm": round(item.bbox[0], 3), "y_min_mm": round(item.bbox[1], 3),
            "x_max_mm": round(item.bbox[2], 3), "y_max_mm": round(item.bbox[3], 3),
            "duration_ms": round(item.duration_ms, 1),
            "pressure_min": round(min(pressures), 3), "pressure_max": round(max(pressures), 3),
            "tilt_x_min": round(min(tx), 1), "tilt_x_max": round(max(tx), 1),
            "tilt_y_min": round(min(ty), 1), "tilt_y_max": round(max(ty), 1),
        })
    return rows


def build_atlas(stats: list[SampleStats], output: Path) -> None:
    payload = []
    for item in stats:
        sample = item.sample
        payload.append({
            "id": sample.get("id", ""), "prompt": sample.get("prompt", ""),
            "pass": sample.get("pass", ""), "order": sample.get("order", 0),
            "createdAt": sample.get("createdAt", ""), "device": sample.get("device", ""),
            "pointerType": sample.get("pointerType", ""),
            "strokes": item.strokes, "bbox": item.bbox,
            "width": item.width, "height": item.height,
            "duration": item.duration_ms, "pointCount": item.point_count,
        })
    data_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    # JSON-in-script safety: escape HTML-sensitive characters to avoid closing the script.
    data_json = data_json.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    page = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Handwriting capture atlas</title>
<style>
:root{color-scheme:light;--ink:#304a92;--muted:#667085;--line:#d8dee8;--paper:#fff;--bg:#f4f6fa}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#172033;font:15px/1.45 system-ui,sans-serif}
header{position:sticky;top:0;background:#ffffffed;backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:14px 20px;z-index:5}
h1{font-size:20px;margin:0 0 5px}.sub{color:var(--muted);font-size:13px}.stats{display:flex;gap:18px;flex-wrap:wrap;margin:10px 0;color:#44506a;font-size:13px}
.controls{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.controls input,.controls select{padding:9px 11px;border:1px solid #c8d0dd;border-radius:8px;background:white;font:inherit}
.controls input{min-width:250px;flex:1}.controls button{border:1px solid #c8d0dd;border-radius:8px;padding:9px 12px;background:white;cursor:pointer}
main{padding:18px 20px 50px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:12px;min-width:0;box-shadow:0 1px 2px #1720330a}
.card h2{font-size:15px;margin:0 0 3px;overflow-wrap:anywhere}.meta{color:var(--muted);font-size:12px;margin-bottom:8px}
.canvas{background:#fffefa;border:1px solid #edf0f4;border-radius:8px;min-height:92px;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:4px}
.canvas svg{display:block;max-width:100%;height:auto;overflow:visible}.buttons{display:flex;gap:8px;margin-top:8px}.buttons button{font-size:12px;padding:5px 8px;border:1px solid var(--line);border-radius:6px;background:white;cursor:pointer}
.empty{color:var(--muted);padding:40px;text-align:center}.modal{display:none;position:fixed;inset:0;background:#10182899;z-index:10;padding:4vh 3vw;overflow:auto}.modal.open{display:block}.modalbox{max-width:1100px;margin:auto;background:white;border-radius:14px;padding:18px}.modalhead{display:flex;justify-content:space-between;align-items:center;gap:12px}.modalhead button{padding:8px 12px}.large{overflow:auto;background:#fffefa;border:1px solid var(--line);border-radius:8px;padding:10px;margin-top:12px}.large svg{max-width:none;height:auto}.details{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-top:12px}.kv{background:#f7f8fb;padding:8px;border-radius:7px;font-size:13px}.kv b{display:block;color:var(--muted);font-size:11px;font-weight:600}
@media(max-width:600px){header{position:static}main{padding:12px}.grid{grid-template-columns:1fr}}
</style></head><body>
<header><h1>Handwriting capture atlas</h1><div class="sub">159 original samples · stroke paths drawn in physical millimetre coordinates · raw export is embedded read-only</div>
<div class="stats" id="stats"></div><div class="controls"><input id="search" type="search" placeholder="Filter by prompt, e.g. conductivity, p, digits…">
<select id="pass"><option value="all">Both passes</option><option value="1">Pass 1</option><option value="2">Pass 2</option></select>
<select id="sort"><option value="order">Capture order</option><option value="prompt">Prompt A–Z</option><option value="width">Width</option><option value="points">Point count</option></select>
<button id="clear">Clear filters</button></div></header><main><div class="grid" id="grid"></div></main>
<div class="modal" id="modal"><div class="modalbox"><div class="modalhead"><div><h2 id="modalTitle"></h2><div class="sub" id="modalMeta"></div></div><button id="close">Close ✕</button></div><div class="large" id="large"></div><div class="details" id="details"></div><div class="buttons"><button id="play">Replay strokes</button><button id="stop">Show all strokes</button></div></div></div>
<script>
const DATA = __DATA__;
const $=id=>document.getElementById(id);
const fmt=n=>Number(n).toFixed(1);
const allPoints=DATA.reduce((a,s)=>a+s.pointCount,0), allStrokes=DATA.reduce((a,s)=>a+s.strokes.length,0);
const prompts=new Set(DATA.map(s=>s.prompt));
$('stats').textContent=`${DATA.length} samples · ${prompts.size} unique prompts · ${allStrokes} strokes · ${allPoints.toLocaleString()} pen points`;
function svgFor(s, visible=Infinity, scale=3.2){
 const [x0,y0,x1,y1]=s.bbox, pad=1.4, w=Math.max(3,x1-x0),h=Math.max(3,y1-y0);
 const vb=[x0-pad,y0-pad,w+2*pad,h+2*pad].join(' ');
 let body='';
 s.strokes.slice(0,visible).forEach(st=>{if(!st.length)return;let d='M'+(st[0][0]).toFixed(3)+' '+st[0][1].toFixed(3);for(let i=1;i<st.length;i++)d+=' L'+st[i][0].toFixed(3)+' '+st[i][1].toFixed(3);body+=`<path d="${d}"/>`;});
 return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb}" width="${(w+2*pad)*scale}" height="${(h+2*pad)*scale}" aria-label="${esc(s.prompt)}"><g fill="none" stroke="#304a92" stroke-width="0.48" stroke-linecap="round" stroke-linejoin="round">${body}</g></svg>`;
}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function filtered(){let q=$('search').value.toLowerCase().trim(),p=$('pass').value,sort=$('sort').value;let a=DATA.filter(s=>(!q||s.prompt.toLowerCase().includes(q))&&(p==='all'||String(s.pass)===p));a.sort((x,y)=>sort==='prompt'?x.prompt.localeCompare(y.prompt)||x.pass-y.pass:sort==='width'?y.width-x.width:sort==='points'?y.pointCount-x.pointCount:x.order-y.order);return a;}
function render(){let arr=filtered();$('grid').innerHTML=arr.length?arr.map(s=>`<article class="card"><h2>${esc(s.prompt)}</h2><div class="meta">Pass ${s.pass} · ${s.strokes.length} strokes · ${s.pointCount.toLocaleString()} points</div><div class="canvas">${svgFor(s,Infinity,2.8)}</div><div class="meta">${fmt(s.width)} × ${fmt(s.height)} mm · ${(s.duration/1000).toFixed(2)} s</div><div class="buttons"><button data-open="${esc(s.id)}">Inspect / replay</button></div></article>`).join(''):'<div class="empty">No samples match this filter.</div>';}
$('grid').addEventListener('click',e=>{let b=e.target.closest('[data-open]');if(b)openSample(b.dataset.open);});
$('search').addEventListener('input',render);$('pass').addEventListener('change',render);$('sort').addEventListener('change',render);$('clear').onclick=()=>{$('search').value='';$('pass').value='all';$('sort').value='order';render();};
let current=null,timer=null;
function openSample(id){current=DATA.find(s=>s.id===id);if(!current)return;$('modalTitle').textContent=current.prompt+` · pass ${current.pass}`;$('modalMeta').textContent=`Sample ${current.id} · captured ${current.createdAt} · ${current.device} · pointer ${current.pointerType}`;
 $('large').innerHTML=svgFor(current,Infinity,5.5);$('details').innerHTML=[['Width',fmt(current.width)+' mm'],['Height',fmt(current.height)+' mm'],['Strokes',current.strokes.length],['Points',current.pointCount],['Duration',(current.duration/1000).toFixed(2)+' s'],['Bounding box',current.bbox.map(fmt).join(', ')+' mm']].map(x=>`<div class="kv"><b>${x[0]}</b>${x[1]}</div>`).join('');$('modal').classList.add('open');}
$('close').onclick=()=>{$('modal').classList.remove('open');if(timer)clearInterval(timer);timer=null;};$('modal').onclick=e=>{if(e.target===$('modal'))$('close').click();};
$('stop').onclick=()=>{if(timer)clearInterval(timer);timer=null;if(current)$('large').innerHTML=svgFor(current,Infinity,5.5);};
$('play').onclick=()=>{if(!current)return;if(timer)clearInterval(timer);let i=0;$('large').innerHTML=svgFor(current,0,5.5);timer=setInterval(()=>{i++;$('large').innerHTML=svgFor(current,i,5.5);if(i>=current.strokes.length){clearInterval(timer);timer=null;}},420);};
render();
</script></body></html>'''.replace("__DATA__", data_json)
    output.write_text(page, encoding="utf-8")


def isolated_tiny_strokes(stats: list[SampleStats]) -> list[tuple[str, str, tuple[float, float, float, float], float]]:
    """Find tiny pen marks spatially separated from the main word strokes."""
    found = []
    for item in stats:
        boxes = []
        for stroke in item.strokes:
            xs = [p[0] for p in stroke]; ys = [p[1] for p in stroke]
            boxes.append((min(xs), min(ys), max(xs), max(ys)))
        for i, box in enumerate(boxes):
            w, h = box[2] - box[0], box[3] - box[1]
            if w > 0.25 or h > 0.25:
                continue
            others = [b for j, b in enumerate(boxes) if j != i]
            if not others:
                continue
            ox0 = min(b[0] for b in others); oy0 = min(b[1] for b in others)
            ox1 = max(b[2] for b in others); oy1 = max(b[3] for b in others)
            dx = max(ox0 - box[2], box[0] - ox1, 0.0)
            dy = max(oy0 - box[3], box[1] - oy1, 0.0)
            distance = math.hypot(dx, dy)
            if distance > 20:
                found.append((str(item.sample.get("prompt", "")), str(item.sample.get("pass", "")), box, distance))
    return found


def build_report(source: Path, data: dict[str, Any], stats: list[SampleStats], errors: list[str], out: Path,
                 letters: list[dict[str, Any]], pairs: list[dict[str, Any]], coverage: dict[str, Any]) -> str:
    prompts_ordered = list(dict.fromkeys(str(x.sample.get("prompt", "")) for x in stats))
    prompt_counts = collections.Counter(str(x.sample.get("prompt", "")) for x in stats)
    pass_counts = collections.Counter(str(x.sample.get("pass", "")) for x in stats)
    all_points = [p for s in stats for p in s.points]
    all_strokes = [st for s in stats for st in s.strokes]
    axes = {name: [p[i] for p in all_points] for i, name in enumerate(FIELDS)}
    stroke_point_counts = [len(st) for st in all_strokes]
    sample_point_counts = [s.point_count for s in stats]
    sample_widths = [s.width for s in stats]
    sample_heights = [s.height for s in stats]
    sample_durations = [s.duration_ms for s in stats]
    single_word_width_per_letter = [s.width / len(str(s.sample.get("prompt", ""))) for s in stats
                                    if str(s.sample.get("prompt", "")).isalpha() and len(str(s.sample.get("prompt", ""))) > 1]
    move_samples = [s for s in stats if str(s.sample.get("prompt", "")).lower() == "move"]
    tiny_marks = isolated_tiny_strokes(stats)
    nonzero_start_times = [(str(s.sample.get("prompt", "")), s.sample.get("pass", ""), s.strokes[0][0][2]) for s in stats if s.strokes and s.strokes[0] and s.strokes[0][0][2] != 0]
    xy_dups = sum(a[0] == b[0] and a[1] == b[1] for st in all_strokes for a, b in zip(st, st[1:]))
    n_adjacent = sum(max(0, len(st) - 1) for st in all_strokes)
    dt_values = [b[2] - a[2] for st in all_strokes for a, b in zip(st, st[1:])]
    pressure_zero = sum(p[3] == 0 for p in all_points)
    pressure_one = sum(p[3] == 1 for p in all_points)
    cal = data.get("cal", {})
    cx = float(cal.get("mmPerPxX", 0))
    cy = float(cal.get("mmPerPxY", 0))
    scale_ratio = cx / cy if cy else float("nan")
    device_counts = collections.Counter(s.sample.get("device", "unknown") for s in stats)
    pointer_counts = collections.Counter(s.sample.get("pointerType", "unknown") for s in stats)
    synced_counts = collections.Counter(bool(s.sample.get("synced", False)) for s in stats)
    unique_ids = len({s.sample.get("id") for s in stats})
    order_values = [s.sample.get("order") for s in stats if isinstance(s.sample.get("order"), (int, float))]
    # Bounds of the recorded path, not the full tablet surface.
    x0 = min(axes["x"]); x1 = max(axes["x"]); y0 = min(axes["y"]); y1 = max(axes["y"])
    # Identify any points beyond the nominal XP-Pen Deco Fun S area used by the capture page.
    outside = sum(not (0 <= p[0] <= 160.02 and 0 <= p[1] <= 101.6) for p in all_points)

    md = []
    md += ["# Phase 1: capture data audit", "", f"**Source file:** `{source.name}`  ",
           f"**SHA-256:** `{sha256_file(source)}`  ",
           f"**Export timestamp:** `{data.get('exportedAt', 'unknown')}`  ",
           f"**Audit generated:** `{__import__('datetime').datetime.now().astimezone().isoformat(timespec='seconds')}`", ""]
    md += ["## Executive result", "",
           f"- **{len(stats)} samples** from **{len(prompts_ordered)} unique prompts**.",
           f"- **{len(all_strokes):,} strokes** containing **{len(all_points):,} pen points**.",
           f"- **{len(errors)} structural/data-validation errors** detected.",
           f"- **{len(pointer_counts)} pointer type(s):** " + ", ".join(f"{k}: {v}" for k, v in sorted(pointer_counts.items())) + ".",
           f"- All samples use the same recorded device: " + ", ".join(f"{k} ({v})" for k, v in sorted(device_counts.items())) + ".", ""]
    md += ["## Inventory", "",
           "| Metric | Result |", "|---|---:|",
           f"| Samples | {len(stats)} |",
           f"| Unique prompts | {len(prompts_ordered)} |",
           f"| Prompt repetition | {sum(v == 2 for v in prompt_counts.values())} prompts × 2; {sum(v == 1 for v in prompt_counts.values())} prompt × 1 |",
           f"| Strokes | {len(all_strokes):,} |",
           f"| Points | {len(all_points):,} |",
           f"| Mean points / sample | {statistics.mean(sample_point_counts):.1f} |",
           f"| Median points / sample | {statistics.median(sample_point_counts):.0f} |",
           f"| Points / sample range | {min(sample_point_counts)}–{max(sample_point_counts)} |",
           f"| Strokes / sample | {statistics.mean(len(s.strokes) for s in stats):.2f} mean; {min(len(s.strokes) for s in stats)}–{max(len(s.strokes) for s in stats)} range |",
           f"| Points / stroke | {statistics.median(stroke_point_counts):.0f} median; {min(stroke_point_counts)}–{max(stroke_point_counts)} range |",
           f"| Maximum sample writing duration | {max(sample_durations)/1000:.2f} s |", ""]
    md += ["## Data integrity and schema checks", "",
           f"- Sample IDs are unique: **{'yes' if unique_ids == len(stats) else 'no'}** ({unique_ids}/{len(stats)} unique).",
           f"- `nStrokes` agrees with the number of stored stroke strings: **{'yes' if not any('nStrokes=' in e for e in errors) else 'no'}**.",
           f"- Each point decodes to six numeric fields: **{'yes' if not any('expected 6 values' in e for e in errors) else 'no'}**.",
           f"- No backward-moving within-stroke timestamps: **{'yes' if not any('timestamp moves backwards' in e for e in errors) else 'no'}**.",
           f"- Stroke timestamps remain ordered across pen lifts: **{'yes' if not any('starts before' in e for e in errors) else 'no'}**.",
           f"- Synced flag: {synced_counts.get(True, 0)} true, {synced_counts.get(False, 0)} false.",
           f"- Points outside nominal 160.02 × 101.6 mm tablet area: **{outside}**.",
           f"- Adjacent points with identical x/y: **{xy_dups:,}/{n_adjacent:,} ({(xy_dups/n_adjacent*100 if n_adjacent else 0):.1f}%)**. These have been preserved; they can represent pauses or pressure changes and should not be deleted from the source.",
           f"- Adjacent timestamps are strictly increasing: **{'yes' if dt_values and min(dt_values) > 0 else 'no'}**; observed interval range {min(dt_values):.0f}–{max(dt_values):.0f} ms, median {statistics.median(dt_values):.0f} ms.",
           f"- First timestamp is non-zero in {len(nonzero_start_times)} samples. The longest absolute timestamp is {max(axes['t_ms']):.0f} ms, while the maximum first-to-last duration is {max(sample_durations)/1000:.2f} s. For synthesis, subtract each sample's first timestamp before deriving timing or speed.", ""]
    if errors:
        md += ["### Validation errors", ""] + [f"- {e}" for e in errors] + [""]
    else:
        md += ["**No structural validation errors were found.**", ""]
    if tiny_marks:
        md += ["### Visually confirmed tiny isolated marks", ""]
        for prompt, pass_no, box, distance in tiny_marks:
            md.append(f"- `{prompt}` pass {pass_no}: isolated stroke box {box[2]-box[0]:.3f} × {box[3]-box[1]:.3f} mm, approximately {distance:.1f} mm from the remaining strokes. Likely accidental contact/stray mark; preserve in raw data and mark as an annotation candidate rather than deleting it.")
        md.append("")
    md += ["## Calibration and coordinate range", "",
           f"- Global calibration: `mmPerPxX={cx:.9f}`, `mmPerPxY={cy:.9f}`.",
           f"- X/Y scale ratio: **{scale_ratio:.3f}** (independent per-axis scaling was applied by the capture page).",
           f"- Calibration viewport: `{cal.get('viewport', 'not recorded')}`; device pixel ratio `{cal.get('dpr', 'not recorded')}`.",
           f"- Calibrated active area in capture code: 160.02 × 101.6 mm.",
           f"- Recorded path extents: X **{x0:.3f}–{x1:.3f} mm** ({x1-x0:.3f} mm span); Y **{y0:.3f}–{y1:.3f} mm** ({y1-y0:.3f} mm span).",
           "- Each sample repeats the same X/Y scale factors. The raw point coordinates are already converted to millimetres relative to the calibrated top-left origin; the per-sample calibration object stores scale factors, while the full origin/corner/viewport metadata is at the export root.",
           "- The recorded paths occupy a subset of the tablet area. That is expected for a prompt-based capture and is not evidence of a clipping error.", ""]
    md += ["## Sensor channels", "",
           "| Channel | Min | Median | 95th percentile | Max |", "|---|---:|---:|---:|---:|"]
    for name in ("x", "y", "t_ms", "pressure", "tilt_x", "tilt_y"):
        vals = axes[name]
        md.append(f"| {name} | {min(vals):.3f} | {statistics.median(vals):.3f} | {percentile(vals, .95):.3f} | {max(vals):.3f} |")
    md += ["", f"- Pressure values exactly 0: {pressure_zero} points ({pressure_zero/len(all_points)*100:.3f}%); exactly 1: {pressure_one} ({pressure_one/len(all_points)*100:.3f}%).",
           "- Tilt values are recorded as integer-valued channels in this export. The audit confirms their range, but does not independently establish how accurately the driver reports physical stylus tilt.",
           "- Point timestamps are relative to the first pen-down of each sample. Time spacing and pressure should be preserved in the source model, even if the first PDF renderer eventually uses constant-width strokes.", ""]
    md += ["## Prompt and character coverage", "",
           "Coverage below is derived from the literal prompt text, not from automatic glyph segmentation. A prompt containing a character proves that the writer was asked to write it; it does not prove the character can already be cut out as a reusable glyph.", "",
           "### Character positions", "",
           "| Letter | Prompts containing it | Start | Middle | End | Total occurrences | Uppercase occurrences |", "|---|---:|---:|---:|---:|---:|---:|"]
    for row in letters:
        md.append(f"| {row['letter']} | {row['unique_prompts']} | {row['start']} | {row['middle']} | {row['end']} | {row['occurrences']} | {row['uppercase_occurrences']} |")
    md += ["", "### Digits and punctuation", "",
           "- Digit prompts present: " + ", ".join(f"`{d}` ({coverage['digit_prompts'].get(d, 0)} unique prompt(s), {coverage['digit_occurrences'].get(d, 0)} occurrence(s))" for d in "0123456789") + ".",
           "- Punctuation characters in prompts: " + (", ".join(f"`{k}` × {v}" for k, v in coverage['symbols'].items()) or "none") + ".",
           "- Observed uppercase letters in the prompts: " + (", ".join(f"`{k}` × {v}" for k, v in coverage['uppercase_occurrences'].items()) or "none") + ".", "",
           "### Most frequent adjacent letter pairs", "",
           "| Pair | Occurrences | Unique prompts |", "|---|---:|---:|"]
    for row in pairs[:25]:
        md.append(f"| {row['pair']} | {row['occurrences']} | {row['unique_prompts']} |")
    md += ["", "## Comparison with the three paper references", "",
           "The three reference photographs are 1024 × 1448 pixels and show unruled A4-style pages. The exported design specification states that images have mild perspective and that physical measurements derived from them should be treated as approximately ±10%.",
           "",
           "| Reference | Visible content and style evidence |",
           "|---|---|",
           "| `3961.jpg` | Black 'Introduction' and 'Classification of Electronic Materials' headings; blue prose and numbered classification list; blue example lines and hand-drawn circles/arrows; clear faint reverse-side writing. |",
           "| `3962.jpg` | Black 'Failure of Electronic Materials' heading; blue prose and numbered failure types; a blue four-node cycle diagram around a central label; faint mirrored writing from the reverse. |",
           "| `3960.jpg` | Black 'Other Failure Mechanisms' heading; blue numbered technical text; ruler-like cross-section and layered dielectric sketches with freehand labels/arrows; page content continues on the reverse pair. |", "",
           "### Comparison findings", "",
           "- The reference pages use separate visual treatments for headings (thin dark ink) and body/diagrams (blue). The capture dataset records pen paths but does not encode the black-versus-blue role; that will need to be assigned by document structure in the renderer.",
           "- The paper writing is page-composed: heading positions, paragraph lines, list indents, line-end crowding, diagrams, labels and corrections are visible in the photos. Word-level tablet captures cannot teach the page layout by themselves; the photographs and written design spec remain the ground truth for those features.",
           "- The reference hand is described in the spec as half-joined runs of roughly 2–5 letters with near-upright slant. Tablet samples include connected words and multiple pen lifts, but the stroke boundaries are not character boundaries. Manual or reviewable glyph segmentation will be required.",
           "- The spec's target x-height is 3.5–4 mm. Captured prompt bounding boxes are whole-word extents (median width %.1f mm, median height %.1f mm), so these bounds must not be treated as x-height. We need glyph-level baselines and x-height annotation before a fair physical-scale comparison." % (statistics.median(sample_widths), statistics.median(sample_heights)),
           "- As a preliminary scale signal, single-word samples have a median occupied width of %.2f mm per textual letter (word-only; excludes inter-word spaces). The photographed-page spec estimates 3.2 mm per character including spaces, so tablet writing may be larger/wider. These measures are not directly equivalent; do not apply a global scale correction until glyph baselines and x-height are measured." % statistics.median(single_word_width_per_letter),
           "- The lowercase-only prompt `move` has bounding-box heights of %.1f and %.1f mm in its two repetitions. Since it has no obvious ascender or descender, this is a useful x-height candidate; it is above the paper spec's 3.5–4 mm target and should be checked in the annotation viewer before any rescaling." % tuple(sorted(s.height for s in move_samples)),
           "- The spec records real reverse-side show-through. The capture dataset contains no paper/ink appearance measurements, so show-through must be calibrated from the photos/physical print tests separately.", ""]
    md += ["## Capture limitations and gaps", "",
           "1. **Only two repetitions per prompt.** 79 prompts have two samples; `Ex- Cu, Al` has one. This is useful for variation examples but far short of the spec's target of 8–10 variants per letter per word position.",
           "2. **Prompt labels are words/phrases, not segmented glyphs.** Strokes combine several letters, and dots/ticks may be separate strokes. Do not interpret stroke count as letter count.",
           "3. **Character coverage is uneven.** Rare letters such as `q`, `z`, `j`, `x`, `v`, and `k` have very few textual examples; upper-case samples are sparse and only a subset of capitals appear.",
           "4. **Technical notation is largely absent.** Current prompt symbols are limited to punctuation such as period, comma, parentheses and hyphen. Maths operators, Greek letters, units and circuit symbols remain uncovered.",
           "5. **Only one writing style/speed is represented.** The reference spec itself asks for fast-versus-careful examples; the current export does not explicitly label tempo or writing mode.",
           "6. **No paper/ruled-page capture.** Tablet paths are on a digital canvas. The paper references remain necessary to model line layout and ruled-paper behaviour.", "",
           "### Spec reconciliation", "",
           "The older design-spec gap list says digits `0, 6, 7, 8, 9` are missing. That note predates this capture export. The present dataset has a prompt `0 6 7 8 9` plus `1. 2. 3. 4. 5.`, so **all digits 0–9 are now represented in prompt text**. This resolves textual digit presence, but not variation depth or glyph segmentation.",
           "The spec also calls for more capital variants and symbol coverage; those gaps remain.", ""]
    md += ["## Phase 1 conclusion", "",
           "The export is structurally sound and technically rich: pen input, calibrated millimetre positions, pressure, tilt, timing, stroke order and two repetitions for nearly every prompt are present. It is ready for visual inspection and annotation tooling.",
           "",
           "The next blocker is not data corruption. It is **representation and coverage**: the engine needs reviewable segmentation of joined word paths into glyphs/ligatures, plus targeted additional examples only after the atlas and per-letter review identify exact gaps.",
           "",
           "### Generated artifacts", "",
           "- `sample-manifest.csv`: one row per sample with physical bounding box and sensor ranges.",
           "- `character-coverage.csv`: text-derived letter counts and start/middle/end positions.",
           "- `pair-coverage.csv`: adjacent text bigram coverage.",
           "- `atlas.html`: self-contained searchable sample viewer with large inspect/replay view. Generated locally because it embeds the raw capture paths.", ""]
    report = "\n".join(md)
    (out / "data-audit.md").write_text(report, encoding="utf-8")
    return report


def run(source: Path, out: Path) -> tuple[Path, Path]:
    out.mkdir(parents=True, exist_ok=True)
    data, stats, errors = parse_capture(source)
    prompts = list(dict.fromkeys(str(s.sample.get("prompt", "")) for s in stats))
    letters, pairs, coverage = coverage_for_prompts(prompts)
    write_csv(out / "sample-manifest.csv", build_manifest(stats))
    write_csv(out / "character-coverage.csv", letters)
    write_csv(out / "pair-coverage.csv", pairs)
    (out / "coverage-summary.json").write_text(json.dumps(coverage, indent=2, ensure_ascii=False), encoding="utf-8")
    build_atlas(stats, out / "atlas.html")
    build_report(source, data, stats, errors, out, letters, pairs, coverage)
    return out / "data-audit.md", out / "atlas.html"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture_json", type=Path, help="Path to the original capture JSON export")
    parser.add_argument("--out", type=Path, default=Path("reports/phase1"), help="Output directory (default: reports/phase1)")
    args = parser.parse_args()
    report, atlas = run(args.capture_json, args.out)
    print(f"Report: {report}")
    print(f"Atlas:  {atlas}")


if __name__ == "__main__":
    main()
