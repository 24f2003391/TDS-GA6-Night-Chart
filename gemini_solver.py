#!/usr/bin/env python3
"""Optional Gemini chart-reading fallback. Requires GEMINI_API_KEY in .env."""
from __future__ import annotations
import json, os
from pathlib import Path

PROMPT = """You are extracting data for a chart-retrieval task.
Read the supplied chart screenshot and page text. Return ONLY JSON:
{"assignment":"string or null","values":{"D01":12345}}
Rules:
- Include only values visibly supported by the chart or page.
- Values must be whole-dollar integers.
- Do not estimate, interpolate, or invent missing values.
- If labels or values cannot be read confidently, omit them.
- Do not include explanatory prose or markdown."""

def solve_with_gemini(folder: Path) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"status": "skipped", "reason": "GEMINI_API_KEY is not configured"}
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        image_path = folder / "chart.png"
        text_path = folder / "question_data.txt"
        parts = [PROMPT]
        if text_path.exists():
            parts.append("PAGE TEXT:\n" + text_path.read_text(encoding="utf-8", errors="ignore")[:30000])
        if image_path.exists():
            parts.append(types.Part.from_bytes(data=image_path.read_bytes(), mime_type="image/png"))
        assignment_image = folder / "assignment_page.png"
        if assignment_image.exists():
            parts.append("Assignment page screenshot (use it to read the exact assignment identifier and instructions):")
            parts.append(types.Part.from_bytes(data=assignment_image.read_bytes(), mime_type="image/png"))
        tooltip_path = folder / "tooltips.json"
        if tooltip_path.exists():
            parts.append("Captured interactive tooltip readings:\\n" + tooltip_path.read_text(encoding="utf-8")[:30000])
        assignment_text = folder / "assignment_page.txt"
        if assignment_text.exists():
            parts.append("Assignment page text:\\n" + assignment_text.read_text(encoding="utf-8", errors="ignore")[:30000])
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=parts,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0),
        )
        data = json.loads(response.text)
        return {"status": "candidate_found", "data": data}
    except Exception as exc:
        return {"status": "error", "reason": f"{type(exc).__name__}: {exc}"}
