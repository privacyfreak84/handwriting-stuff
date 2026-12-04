#!/usr/bin/env python3
"""Generate provisional glyph point ranges from prompt text and x geometry."""
from __future__ import annotations
from typing import Any
try:
    from .glyph_annotations import parse_stroke_points
except ImportError:
    from glyph_annotations import parse_stroke_points


def _weight(ch: str) -> float:
    if ch in "ilI1.,'`!|": return 0.52
    if ch in "mwMW@%": return 1.35
    if ch.isupper(): return 1.12
    if ch.isspace(): return 0.70
    return 1.0


def _position(chars: list[str], index: int) -> str:
    before_text = "".join(chars[:index])
    after_text = "".join(chars[index + 1:])
    before = before_text.rsplit(None, 1)[-1] if before_text.strip() else ""
    after = after_text.split(None, 1)[0] if after_text.strip() else ""
    if not before and not after: return "isolated"
    if not before: return "initial"
    if not after: return "final"
    return "medial"


def propose_sample_annotations(sample: dict[str, Any], *, existing_annotations: list[dict[str, Any]] | None = None):
    """Return provisional annotations and counts; visual acceptance is still required."""
    chars = list(str(sample.get("prompt", "")))
    if not chars or not any(not c.isspace() for c in chars):
        return [], {"created": 0, "skipped_characters": 0, "assigned_points": 0, "total_points": 0, "reversed": False}
    strokes = [parse_stroke_points(s) for s in sample.get("strokes", [])]
    all_points = [p for stroke in strokes for p in stroke]
    if not all_points:
        return [], {"created": 0, "skipped_characters": sum(not c.isspace() for c in chars), "assigned_points": 0, "total_points": 0, "reversed": False}
    weights = [_weight(c) for c in chars]
    total_weight = sum(weights); thresholds=[]; running=0.0
    for weight in weights:
        running += weight; thresholds.append(running / total_weight)
    xs=[p[0] for p in all_points]; min_x=min(xs); max_x=max(xs); span=max(.001,max_x-min_x)
    mean_x=sum(xs)/len(xs); mean_i=(len(xs)-1)/2
    reversed_writing=sum((i-mean_i)*(x-mean_x) for i,x in enumerate(xs)) < 0
    sid=str(sample.get("id", ""))
    reserved: dict[int,set[int]]={}
    for ann in existing_annotations or []:
        if ann.get("sample_id") != sid: continue
        if ann.get("source_method")=="geometry-x-width" and ann.get("review_status","proposed")=="proposed": continue
        for comp in ann.get("components",[]):
            si,st,en=comp.get("stroke_index"),comp.get("start_point"),comp.get("end_point")
            if all(isinstance(v,int) and not isinstance(v,bool) for v in (si,st,en)):
                reserved.setdefault(si,set()).update(range(st,en+1))
    def char_at_x(x: float) -> int:
        u=(x-min_x)/span
        if reversed_writing: u=1-u
        ci=next((i for i,t in enumerate(thresholds) if u<t),len(chars)-1)
        return -1 if chars[ci].isspace() else ci
    by_char=[[] for _ in chars]
    for si,stroke in enumerate(strokes):
        taken=reserved.get(si,set()); active=-1; start=-1
        for pi,point in enumerate(stroke):
            ci=-1 if pi in taken else char_at_x(point[0])
            if ci != active:
                if active>=0 and start>=0:
                    by_char[active].append({"stroke_index":si,"start_point":start,"end_point":pi-1})
                if ci>=0: active=ci; start=pi
                else: active=-1; start=-1
        if active>=0 and start>=0:
            by_char[active].append({"stroke_index":si,"start_point":start,"end_point":len(stroke)-1})
    proposals=[]; skipped=assigned=0
    for i,ch in enumerate(chars):
        components=by_char[i]
        if not components:
            if not ch.isspace(): skipped+=1
            continue
        is_letter=ch.isalpha() and ch.isascii(); is_digit=ch.isdigit()
        kind="glyph" if is_letter or is_digit else "mark"
        case="upper" if ch.isalpha() and ch.isupper() else "lower" if ch.isalpha() else "none"
        assigned += sum(c["end_point"]-c["start_point"]+1 for c in components)
        proposals.append({"id":f"proposal-{sid}-{i}","sample_id":sid,"text":ch,"kind":kind,"case":case,
            "word_position":_position(chars,i),"variant":None,"tempo_tags":["auto-proposed"],"confidence":0.25,
            "review_status":"proposed","source_method":"geometry-x-width","components":components,"metrics":{},
            "notes":"Automatic proposal from prompt character widths and source x-coordinates. Visually inspect boundaries, joins, dots and stray marks before accepting."})
    return proposals,{"created":len(proposals),"skipped_characters":skipped,"assigned_points":assigned,
                      "total_points":len(all_points),"reversed":reversed_writing}
