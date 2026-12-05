#!/usr/bin/env python3
"""Build tools/gold_labeller.html: a self-contained page for hand-labelling letter boundaries.

The page embeds the selected words' stroke geometry, so it opens straight from disk
(no server). The labeller clicks each letter boundary along the pen path in order, then
assigns every delayed stroke (i-dots, t-crossbars) to its letter, and exports a gold JSON.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

try:
    from .glyph_annotations import parse_stroke_points, sha256_file
    from .segmenter_v2 import classify_strokes
except ImportError:
    from glyph_annotations import parse_stroke_points, sha256_file
    from segmenter_v2 import classify_strokes

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "data/raw/handwriting-capture-2026-12-04-13-35.json"
OUT = ROOT / "tools/gold_labeller.html"

# Hard-first selection: long, looped, capitalised, many dots/crossbars.
GOLD_WORDS = [
    "Semiconductors", "conductivity", "interconnect", "Breakdown", "Dielectric", "Insulators",
    "resistance", "vibration", "oxidation", "magnetic", "physical", "pressure", "plastic",
    "humidity", "properly", "quickly", "radiation", "repeated", "corrosion", "ferrites",
    "fatigue", "damages", "hillocks", "cracks", "Copper", "heating", "conductor", "between",
    "charge", "current", "density", "surface", "rubber", "Silicon", "Thermal", "Failure",
]

TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gold boundary labeller</title>
<style>
:root{--bg:#fafaf7;--fg:#1d1d1b;--mut:#6b6b66;--line:#d9d9d2;--acc:#1f5eff}
@media (prefers-color-scheme:dark){:root{--bg:#171715;--fg:#ececE6;--mut:#9a9a92;--line:#3a3a36;--acc:#7aa2ff}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--fg)}
header{padding:12px 18px;border-bottom:1px solid var(--line);display:flex;gap:16px;align-items:center;flex-wrap:wrap}
h1{font-size:15px;margin:0}.mut{color:var(--mut)}
main{padding:14px 18px;max-width:1240px;margin:auto}
#word{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 4px}
.L{min-width:34px;padding:4px 8px;border-radius:8px;border:2px solid var(--line);font:600 22px ui-monospace,monospace;text-align:center;background:transparent;color:var(--fg)}
.L.next{outline:3px solid var(--acc)}.L.btn{cursor:pointer}.L.btn:hover{background:var(--line)}
#msg{min-height:24px;margin:2px 0 8px}
canvas{width:100%;border:1px solid var(--line);border-radius:10px;background:#fff;touch-action:none;cursor:crosshair;display:block}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;align-items:center}
button.b{padding:7px 14px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--fg);font:inherit;cursor:pointer}
button.b:hover{background:var(--line)}button.p{background:var(--acc);color:#fff;border-color:var(--acc)}
button:disabled{opacity:.4;cursor:default}
kbd{border:1px solid var(--line);border-radius:4px;padding:0 5px;font-size:12px}
</style></head><body>
<header><h1>Gold boundary labeller</h1><span class="mut" id="prog"></span>
<span class="mut">Backspace = undo &nbsp; Enter = next word &nbsp; S = skip word</span></header>
<main>
<div id="word"></div>
<div id="msg"></div>
<canvas id="cv" width="1200" height="320"></canvas>
<div class="row">
 <button class="b" id="undo">Undo</button><button class="b" id="reset">Reset word</button>
 <button class="b" id="skip">Skip word</button>
 <button class="b" id="prev">&larr; Previous</button><button class="b p" id="next" disabled>Next &rarr;</button>
 <span style="flex:1"></span>
 <button class="b p" id="export">Export gold JSON</button>
</div>
<p class="mut" style="margin-top:14px;max-width:80ch">Step 1: click the pen path where each letter ends and the next begins, in order, following the highlighted pair. Put it in the middle of the join between two letters (or at the pen-lift). Step 2: for each grey dot/crossbar stroke, click the letter it belongs to (or &ldquo;ignore&rdquo; for a stray mark). Progress is saved in this browser automatically; use Export whenever you want to hand me the file.</p>
</main>
<script>
const DATA = __DATA__;
const SHA = "__SHA__";
const KEY = "gold-labeller-v1-" + SHA.slice(0,12);
const COL = ["#1f77b4","#ff7f0e","#2ca02c","#d62728","#9467bd","#8c564b","#e377c2","#7f7f7f","#bcbd22","#17becf"];
let state = {};          // sample_id -> {cuts:[[si,pi]], delayed:{si:letterIdx}, skipped:bool}
try { state = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { state = {}; }
let wi = 0; let view = null; let hover = null;
const $ = id => document.getElementById(id);
const cv = $("cv"), ctx = cv.getContext("2d");
function save(){ try { localStorage.setItem(KEY, JSON.stringify(state)); } catch(e){} }
function S(){ const w = DATA.words[wi]; return state[w.id] || (state[w.id] = {cuts:[], delayed:{}, skipped:false}); }

function geom(){
  const w = DATA.words[wi]; let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
  w.strokes.forEach(s=>{ for(let i=0;i<s.length;i+=2){ x0=Math.min(x0,s[i]);x1=Math.max(x1,s[i]);y0=Math.min(y0,s[i+1]);y1=Math.max(y1,s[i+1]);} });
  const pad = 20, k = Math.min((cv.width-2*pad)/(x1-x0), (cv.height-2*pad)/(y1-y0));
  const ox = (cv.width-(x1-x0)*k)/2 - x0*k, oy = (cv.height-(y1-y0)*k)/2 - y0*k;
  return {k, px:(x)=>x*k+ox, py:(y)=>y*k+oy};
}
// flat list of main-path points in time order
function mainPts(){
  const w = DATA.words[wi]; const out=[]; let g=0;
  w.main.forEach(si=>{ const s=w.strokes[si]; for(let i=0,pi=0;i<s.length;i+=2,pi++) out.push({si,pi,x:s[i],y:s[i+1],g:g++}); });
  return out;
}
function cutG(c, pts){ return pts.findIndex(p=>p.si===c[0] && p.pi===c[1]); }
function letterOfPoint(g, cutsG){ let k=0; while(k<cutsG.length && g>=cutsG[k]) k++; return k; }

function draw(){
  const w = DATA.words[wi], st = S(), G = geom(), pts = mainPts();
  ctx.clearRect(0,0,cv.width,cv.height);
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  const cutsG = st.cuts.map(c=>cutG(c,pts));
  // main strokes, coloured by current letter
  w.main.forEach(si=>{
    const s = w.strokes[si]; let g0 = pts.findIndex(p=>p.si===si && p.pi===0);
    let prevK = -1; ctx.lineWidth = 3;
    for(let i=2,pi=1;i<s.length;i+=2,pi++){
      const k = letterOfPoint(g0+pi, cutsG);
      ctx.strokeStyle = (k<=st.cuts.length && k<w.letters.length) ? COL[k%10] : "#333";
      ctx.beginPath(); ctx.moveTo(G.px(s[i-2]),G.py(s[i-1])); ctx.lineTo(G.px(s[i]),G.py(s[i+1])); ctx.stroke();
    }
  });
  // delayed strokes
  const nextD = w.delayed.find(si=>!(si in st.delayed));
  w.delayed.forEach(si=>{
    const s = w.strokes[si]; const assigned = si in st.delayed;
    ctx.lineWidth = (si===nextD && st.cuts.length===w.letters.length-1) ? 5 : 3;
    ctx.strokeStyle = assigned ? (st.delayed[si]>=0 ? COL[st.delayed[si]%10] : "#bbb")
                    : (si===nextD && st.cuts.length===w.letters.length-1 ? "#e00000" : "#999");
    ctx.beginPath();
    for(let i=0;i<s.length;i+=2){ const X=G.px(s[i]),Y=G.py(s[i+1]); i? ctx.lineTo(X,Y):ctx.moveTo(X,Y); }
    ctx.stroke();
  });
  // cut markers
  st.cuts.forEach((c,i)=>{ const p = pts[cutG(c,pts)]; if(!p) return;
    ctx.fillStyle="#000"; ctx.beginPath(); ctx.arc(G.px(p.x),G.py(p.y),6,0,7); ctx.fill();
    ctx.fillStyle="#fff"; ctx.beginPath(); ctx.arc(G.px(p.x),G.py(p.y),3.2,0,7); ctx.fill(); });
  if(hover && st.cuts.length < w.letters.length-1){
    ctx.strokeStyle="#1f5eff"; ctx.lineWidth=2; ctx.beginPath(); ctx.arc(G.px(hover.x),G.py(hover.y),9,0,7); ctx.stroke(); }
}

function ui(){
  const w = DATA.words[wi], st = S(), K = w.letters.length;
  const nCuts = st.cuts.length, cutsDone = nCuts >= K-1;
  const el = $("word"); el.innerHTML = "";
  const nextD = w.delayed.find(si=>!(si in st.delayed));
  w.letters.forEach((ch,i)=>{
    const d = document.createElement(cutsDone && nextD!==undefined ? "button" : "div");
    d.className = "L" + (cutsDone && nextD!==undefined ? " btn" : "");
    d.textContent = ch; d.style.borderColor = COL[i%10];
    if(!cutsDone && (i===nCuts || i===nCuts+1)) d.classList.add("next");
    if(cutsDone && nextD!==undefined) d.onclick = ()=>assign(nextD,i);
    el.appendChild(d);
  });
  if(cutsDone && nextD!==undefined){
    const ig = document.createElement("button"); ig.className="b"; ig.textContent="ignore (stray mark)";
    ig.onclick = ()=>assign(nextD,-1); el.appendChild(ig);
  }
  let msg;
  if(st.skipped) msg = "Word skipped.";
  else if(!cutsDone) msg = `Step 1: click the join between <b>${w.letters[nCuts]}</b> and <b>${w.letters[nCuts+1]}</b> (${nCuts+1} of ${K-1}).`;
  else if(nextD!==undefined) msg = `Step 2: the <span style="color:#e00000"><b>red</b></span> stroke belongs to which letter? Click the letter above (${w.delayed.filter(si=>si in st.delayed).length+1} of ${w.delayed.length}).`;
  else msg = "Done with this word. Press Enter or Next.";
  $("msg").innerHTML = msg;
  const finished = st.skipped || (cutsDone && nextD===undefined);
  $("next").disabled = !finished;
  const doneCount = DATA.words.filter(x=>state[x.id] && (state[x.id].skipped || (state[x.id].cuts.length>=x.letters.length-1 && x.delayed.every(si=>si in state[x.id].delayed)))).length;
  $("prog").textContent = `word ${wi+1} of ${DATA.words.length} — "${w.prompt}" — ${doneCount} labelled`;
  draw();
}
function assign(si,li){ S().delayed[si]=li; save(); ui(); }
function pos(ev){ const r = cv.getBoundingClientRect(); return {x:(ev.clientX-r.left)*cv.width/r.width, y:(ev.clientY-r.top)*cv.height/r.height}; }
function nearest(ev){
  const w = DATA.words[wi], st = S(), G = geom(), pts = mainPts(), m = pos(ev);
  const last = st.cuts.length ? cutG(st.cuts[st.cuts.length-1], pts) : -1;
  let best=null, bd=1e9;
  pts.forEach(p=>{ if(p.g<=last+2) return; const d=Math.hypot(G.px(p.x)-m.x, G.py(p.y)-m.y); if(d<bd){bd=d;best=p;} });
  return bd<40 ? best : null;
}
cv.addEventListener("mousemove", ev=>{ hover = nearest(ev); draw(); });
cv.addEventListener("click", ev=>{
  const w = DATA.words[wi], st = S(); if(st.skipped || st.cuts.length >= w.letters.length-1) return;
  const p = nearest(ev); if(!p){ $("msg").innerHTML = "Click closer to the pen path (and after the previous marker)."; return; }
  st.cuts.push([p.si,p.pi]); save(); ui();
});
function undo(){
  const w = DATA.words[wi], st = S();
  const lastD = Object.keys(st.delayed).map(Number).filter(si=>w.delayed.includes(si)).pop();
  if(st.skipped){ st.skipped=false; }
  else if(lastD!==undefined){ delete st.delayed[lastD]; }
  else st.cuts.pop();
  save(); ui();
}
$("undo").onclick = undo;
$("reset").onclick = ()=>{ state[DATA.words[wi].id] = {cuts:[],delayed:{},skipped:false}; save(); ui(); };
$("skip").onclick = ()=>{ S().skipped = true; save(); ui(); };
$("next").onclick = ()=>{ if(wi<DATA.words.length-1){ wi++; hover=null; ui(); } };
$("prev").onclick = ()=>{ if(wi>0){ wi--; hover=null; ui(); } };
document.addEventListener("keydown", ev=>{
  if(ev.key==="Backspace"){ ev.preventDefault(); undo(); }
  else if(ev.key==="Enter" && !$("next").disabled){ $("next").click(); }
  else if(ev.key==="s" || ev.key==="S"){ $("skip").click(); }
});
$("export").onclick = ()=>{
  const words = DATA.words.map(w=>{ const s = state[w.id]; if(!s) return null;
    const finished = s.skipped || (s.cuts.length>=w.letters.length-1 && w.delayed.every(si=>si in s.delayed));
    if(!finished) return null;
    return {sample_id:w.id, prompt:w.prompt, skipped:!!s.skipped, main_strokes:w.main,
      cuts:s.skipped?[]:s.cuts.map(c=>({stroke_index:c[0],point_index:c[1]})),
      delayed:s.skipped?[]:w.delayed.map(si=>({stroke_index:si,letter_index:s.delayed[si]}))}; }).filter(Boolean);
  const out = {format:"handwriting-gold/1", capture_sha256:SHA, exported_at:new Date().toISOString(), words};
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:"application/json"}));
  a.download = "gold-boundaries.json"; a.click();
};
// start at first unfinished word
(function(){ const i = DATA.words.findIndex(w=>{ const s=state[w.id]; return !s || !(s.skipped || (s.cuts.length>=w.letters.length-1 && w.delayed.every(si=>si in s.delayed))); }); wi = i<0?0:i; })();
ui();
</script></body></html>
"""


def build() -> None:
    data = json.loads(CAPTURE.read_text())
    by_prompt: dict[str, dict] = {}
    for s in data["samples"]:
        by_prompt.setdefault(s["prompt"], s)  # first pass available
    words = []
    for prompt in GOLD_WORDS:
        s = by_prompt[prompt]
        strokes = [np.array(parse_stroke_points(t)) for t in s["strokes"]]
        main, delayed = classify_strokes(strokes)
        words.append({
            "id": s["id"], "prompt": prompt, "letters": list(prompt),
            "main": main, "delayed": delayed,
            "strokes": [[round(float(v), 3) for p in st for v in (p[0], p[1])] for st in strokes],
        })
    html = TEMPLATE.replace("__DATA__", json.dumps({"words": words}, separators=(",", ":"))) \
                   .replace("__SHA__", sha256_file(CAPTURE))
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB, {len(words)} words)")


if __name__ == "__main__":
    build()
