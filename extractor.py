#!/usr/bin/env python3
"""Find date/value series in questionData and captured network responses.

Extraction is conservative: candidates are ranked by completeness, but the
caller must still compare them with the chart before submission.
"""
from __future__ import annotations
import json, re
from pathlib import Path
from typing import Any

DATE_RE = re.compile(r"^D\\d{2}$")
DATE_KEYS = ("date", "day", "label", "x", "category", "name")
VALUE_KEYS = ("revenue", "value", "y", "amount", "sales", "total")

def walk(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        yield obj
        for value in obj:
            yield from walk(value)

def point(item: Any):
    if isinstance(item, dict):
        date = next((item[k] for k in DATE_KEYS if k in item), None)
        value = next((item[k] for k in VALUE_KEYS if k in item), None)
    elif isinstance(item, (list, tuple)) and len(item) >= 2:
        date, value = item[0], item[1]
    else:
        return None
    if isinstance(date, str) and DATE_RE.fullmatch(date.strip()) and isinstance(value, (int, float)) and not isinstance(value, bool):
        return date.strip(), int(round(value))
    return None

def candidates_from(payload: Any):
    found = []
    for node in walk(payload):
        if isinstance(node, dict):
            direct = {str(k): int(round(v)) for k, v in node.items()
                      if DATE_RE.fullmatch(str(k)) and isinstance(v, (int, float)) and not isinstance(v, bool)}
            if len(direct) >= 2:
                found.append(direct)
        elif isinstance(node, list):
            pairs = [point(x) for x in node]
            pairs = [x for x in pairs if x]
            if len(pairs) >= 2:
                found.append(dict(pairs))
    return found

def extract_structured(folder: Path) -> dict:
    found = []
    sources = []
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".json", ".txt"):
            continue
        raw = path.read_text(encoding="utf-8", errors="ignore")
        payloads = []
        try:
            payloads.append(json.loads(raw))
        except Exception:
            pass
        # Network response envelopes store the actual response as a string.
        for envelope in list(payloads):
            if isinstance(envelope, dict) and isinstance(envelope.get("body"), str):
                try:
                    payloads.append(json.loads(envelope["body"]))
                except Exception:
                    pass
        # A JSON response may be saved as plain text rather than a .json file.
        if path.name in ("question_data_response.txt", "question_data.txt"):
            try:
                payloads.append(json.loads(raw))
            except Exception:
                pass
        for payload in payloads:
            for candidate in candidates_from(payload):
                found.append((len(candidate), path.name, candidate))
                sources.append(path.name)
    # Inspect JSON embedded in script tags too.
    html_path = folder / "question_data.html"
    if html_path.exists():
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        for raw in re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.I|re.S):
            raw = raw.strip()
            if not raw or len(raw) > 5000000:
                continue
            try:
                payload = json.loads(raw)
            except Exception:
                continue
            for candidate in candidates_from(payload):
                found.append((len(candidate), "question_data.html<script>", candidate))
    if not found:
        return {"status": "no_structured_series_found", "values": {}, "candidate_count": 0}
    # Preserve the best candidate and report all competing candidates for audit.
    found.sort(key=lambda item: item[0], reverse=True)
    size, source, best = found[0]
    return {
        "status": "candidate_found",
        "values": best,
        "source": source,
        "candidate_count": len(found),
        "candidate_sizes": [item[0] for item in found[:10]],
        "ambiguous": len(found) > 1 and found[1][0] == size and found[1][2] != best,
    }
