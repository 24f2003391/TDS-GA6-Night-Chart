#!/usr/bin/env python3
"""Extract chart values from captured questionData content.

This module deliberately fails closed: it never invents values. It first
looks for structured chart data in JSON/script payloads. Unknown formats are
reported for the AI/visual fallback rather than guessed.
"""
from __future__ import annotations
import json, re
from pathlib import Path
from typing import Any

DATE_RE = re.compile(r"^D\d{2}$")

def walk(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value)

def _normalise_point(item: Any):
    if isinstance(item, dict):
        date = next((item[k] for k in ("date", "day", "label", "x", "category") if k in item), None)
        value = next((item[k] for k in ("revenue", "value", "y", "amount", "sales") if k in item), None)
        if isinstance(date, str) and DATE_RE.fullmatch(date.strip()) and isinstance(value, (int, float)):
            return date.strip(), int(round(value))
    if isinstance(item, (list, tuple)) and len(item) >= 2:
        date, value = item[0], item[1]
        if isinstance(date, str) and DATE_RE.fullmatch(date.strip()) and isinstance(value, (int, float)):
            return date.strip(), int(round(value))
    return None

def extract_structured(folder: Path) -> dict:
    candidates = []
    for path in folder.glob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in walk(payload):
            if isinstance(node, dict):
                direct = {k: v for k, v in node.items()
                          if DATE_RE.fullmatch(str(k)) and isinstance(v, (int, float))}
                if direct:
                    candidates.append(direct)
            elif isinstance(node, list):
                pairs = [_normalise_point(x) for x in node]
                pairs = [x for x in pairs if x]
                if len(pairs) >= 2:
                    candidates.append(dict(pairs))
    # Also inspect JSON script blocks in the HTML document.
    html_path = folder / "question_data.html"
    if html_path.exists():
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        for raw in re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.I|re.S):
            raw = raw.strip()
            if not raw or len(raw) > 5_000_000:
                continue
            try:
                payload = json.loads(raw)
            except Exception:
                continue
            for node in walk(payload):
                if isinstance(node, dict):
                    direct = {k: v for k, v in node.items()
                              if DATE_RE.fullmatch(str(k)) and isinstance(v, (int, float))}
                    if direct:
                        candidates.append(direct)
                elif isinstance(node, list):
                    pairs = [_normalise_point(x) for x in node]
                    pairs = [x for x in pairs if x]
                    if len(pairs) >= 2:
                        candidates.append(dict(pairs))
    # Prefer the largest candidate; do not merge unrelated series.
    candidates.sort(key=len, reverse=True)
    if not candidates:
        return {"status": "needs_chart_specific_extraction", "values": {}, "candidates": 0}
    best = candidates[0]
    return {"status": "candidate_found", "values": best, "candidates": len(candidates)}
