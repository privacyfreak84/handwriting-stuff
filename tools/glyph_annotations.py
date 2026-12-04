#!/usr/bin/env python3
"""Canonical, source-pinned glyph annotation model and validator."""
from __future__ import annotations
import hashlib, json, math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"
DEFAULT_CAPTURE = Path("data/raw/handwriting-capture-2026-12-04-13-35.json")
DEFAULT_SIDECAR = Path("data/annotations/glyph-annotations.json")
WORD_POSITIONS = {"initial", "medial", "final", "isolated", "unknown"}
KINDS = {"glyph", "ligature", "mark", "artifact"}
CASES = {"lower", "upper", "mixed", "none"}
METRIC_KEYS = {"baseline_y_mm", "x_height_mm", "ascender_mm", "descender_mm"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_stroke_points(stroke_text: str) -> list[list[float]]:
    points = []
    for pi, row in enumerate(stroke_text.split(";")):
        values = [float(value) for value in row.split(",")]
        if len(values) != 6 or not all(math.isfinite(v) for v in values):
            raise ValueError(f"invalid point tuple at index {pi}")
        points.append(values)
    if not points:
        raise ValueError("stroke has no points")
    return points


def load_capture_index(path: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("samples"), list):
        raise ValueError("capture root must contain a samples array")
    index = {}
    for sample in data["samples"]:
        if not isinstance(sample, dict) or not isinstance(sample.get("id"), str):
            raise ValueError("capture contains a sample without a string id")
        sid = sample["id"]
        if sid in index:
            raise ValueError(f"duplicate sample id in capture: {sid}")
        strokes = sample.get("strokes")
        if not isinstance(strokes, list):
            raise ValueError(f"sample {sid} has no strokes array")
        counts = [len(parse_stroke_points(stroke)) for stroke in strokes]
        index[sid] = {"prompt": str(sample.get("prompt", "")), "pass": sample.get("pass"),
                      "order": sample.get("order"), "stroke_point_counts": counts}
    return data, index


def new_annotation_document(capture_path: Path) -> dict[str, Any]:
    capture, index = load_capture_index(capture_path)
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset": {"capture_file": capture_path.name, "sha256": sha256_file(capture_path),
                    "exported_at": capture.get("exportedAt"), "sample_count": len(index)},
        "revision": 0, "updated_at": None, "annotations": [],
        "sample_reviews": [{"sample_id": sid, "status": "unreviewed", "quick_review": None, "notes": ""} for sid in index],
    }


def validate_document(document: Any, capture_path: Path) -> list[str]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return ["annotation document must be a JSON object"]
    if document.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION!r}")
    try:
        capture, source_index = load_capture_index(capture_path)
        actual_hash = sha256_file(capture_path)
    except Exception as exc:
        return [f"cannot read source capture: {exc}"]
    dataset = document.get("dataset")
    if not isinstance(dataset, dict):
        errors.append("dataset must be an object"); dataset = {}
    if dataset.get("capture_file") != capture_path.name:
        errors.append(f"dataset.capture_file must be {capture_path.name!r}")
    pinned = dataset.get("sha256")
    if not isinstance(pinned, str) or len(pinned) != 64:
        errors.append("dataset.sha256 must be a 64-character SHA-256 hex string")
    elif pinned != actual_hash:
        errors.append("source capture SHA-256 does not match the annotation document")
    if dataset.get("sample_count") != len(source_index):
        errors.append(f"dataset.sample_count must be {len(source_index)}")
    revision = document.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        errors.append("revision must be a non-negative integer")

    annotations = document.get("annotations")
    if not isinstance(annotations, list):
        errors.append("annotations must be an array"); annotations = []
    ids: set[str] = set()
    occupied: dict[tuple[str, int], list[tuple[int, int, str]]] = {}
    for ai, annotation in enumerate(annotations):
        prefix = f"annotations[{ai}]"
        if not isinstance(annotation, dict):
            errors.append(f"{prefix} must be an object"); continue
        aid = annotation.get("id")
        if not isinstance(aid, str) or not aid.strip():
            errors.append(f"{prefix}.id must be a non-empty string")
        elif aid in ids:
            errors.append(f"{prefix}.id duplicates {aid!r}")
        else:
            ids.add(aid)
        sid = annotation.get("sample_id")
        if not isinstance(sid, str) or sid not in source_index:
            errors.append(f"{prefix}.sample_id does not exist in the source capture")
            counts = []
        else:
            counts = source_index[sid]["stroke_point_counts"]
        label = annotation.get("text")
        if not isinstance(label, str) or not label.strip():
            errors.append(f"{prefix}.text must be a non-empty string")
        for key, allowed in (("kind", KINDS), ("case", CASES), ("word_position", WORD_POSITIONS)):
            value = annotation.get(key, "unknown" if key == "word_position" else "none")
            if not isinstance(value, str) or value not in allowed:
                errors.append(f"{prefix}.{key} must be one of {sorted(allowed)}")
        variant = annotation.get("variant")
        if variant is not None and not isinstance(variant, str):
            errors.append(f"{prefix}.variant must be a string or null")
        if not isinstance(annotation.get("notes", ""), str):
            errors.append(f"{prefix}.notes must be a string")
        for key, allowed in (("review_status", {"proposed", "reviewed"}),
                             ("source_method", {"manual", "geometry-x-width", "human-reviewed"})):
            value = annotation.get(key, "reviewed" if key == "review_status" else "manual")
            if not isinstance(value, str) or value not in allowed:
                errors.append(f"{prefix}.{key} must be one of {sorted(allowed)}")
        confidence = annotation.get("confidence", 1.0)
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0 <= confidence <= 1:
            errors.append(f"{prefix}.confidence must be a finite number from 0 to 1")
        tags = annotation.get("tempo_tags", [])
        if not isinstance(tags, list) or any(not isinstance(tag, str) or not tag.strip() for tag in tags):
            errors.append(f"{prefix}.tempo_tags must be an array of non-empty strings")
        metrics = annotation.get("metrics", {})
        if not isinstance(metrics, dict):
            errors.append(f"{prefix}.metrics must be an object")
        else:
            for key, value in metrics.items():
                if key not in METRIC_KEYS:
                    errors.append(f"{prefix}.metrics has unknown field {key!r}")
                elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    errors.append(f"{prefix}.metrics.{key} must be a finite number")
                elif key != "baseline_y_mm" and value <= 0:
                    errors.append(f"{prefix}.metrics.{key} must be greater than zero")
        components = annotation.get("components")
        if not isinstance(components, list) or not components:
            errors.append(f"{prefix}.components must contain at least one source point range"); continue
        for ci, comp in enumerate(components):
            cp = f"{prefix}.components[{ci}]"
            if not isinstance(comp, dict):
                errors.append(f"{cp} must be an object"); continue
            si, start, end = comp.get("stroke_index"), comp.get("start_point"), comp.get("end_point")
            if isinstance(si, bool) or not isinstance(si, int) or not 0 <= si < len(counts):
                errors.append(f"{cp}.stroke_index is outside sample {sid!r}"); continue
            if any(isinstance(v, bool) or not isinstance(v, int) for v in (start, end)):
                errors.append(f"{cp}.start_point and end_point must be integers"); continue
            count = counts[si]
            if start < 0 or end < start or end >= count:
                errors.append(f"{cp} range must satisfy 0 <= start_point <= end_point < {count}"); continue
            occupied.setdefault((sid, si), []).append((start, end, str(aid)))
    for (sid, si), ranges in occupied.items():
        ordered = sorted(ranges)
        for previous, current in zip(ordered, ordered[1:]):
            if current[0] <= previous[1]:
                errors.append(f"overlapping point ranges in sample {sid!r} stroke {si}: {previous[2]} [{previous[0]}..{previous[1]}] and {current[2]} [{current[0]}..{current[1]}]")

    reviews = document.get("sample_reviews")
    if not isinstance(reviews, list):
        errors.append("sample_reviews must be an array"); reviews = []
    review_ids: set[str] = set()
    for ri, review in enumerate(reviews):
        prefix = f"sample_reviews[{ri}]"
        if not isinstance(review, dict):
            errors.append(f"{prefix} must be an object"); continue
        sid = review.get("sample_id")
        if not isinstance(sid, str) or sid not in source_index:
            errors.append(f"{prefix}.sample_id does not exist in the source capture")
        else:
            if sid in review_ids: errors.append(f"{prefix}.sample_id is duplicated")
            review_ids.add(sid)
        if not isinstance(review.get("status"), str) or review.get("status") not in {"unreviewed", "in_progress", "reviewed"}:
            errors.append(f"{prefix}.status must be unreviewed, in_progress, or reviewed")
        quick_review = review.get("quick_review")
        if quick_review is not None and (not isinstance(quick_review, str) or quick_review not in {"good", "needs_fix"}):
            errors.append(f"{prefix}.quick_review must be null, good, or needs_fix")
        if not isinstance(review.get("notes", ""), str): errors.append(f"{prefix}.notes must be a string")
    if missing := set(source_index) - review_ids:
        errors.append(f"sample_reviews is missing {len(missing)} source sample(s)")
    return errors


def normalise_for_save(document: dict[str, Any], revision: int) -> dict[str, Any]:
    saved = json.loads(json.dumps(document, ensure_ascii=False))
    saved["revision"] = revision
    saved["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return saved
