#!/usr/bin/env python3
"""Build, publish and submit a validated GA6 report."""
from __future__ import annotations
import json
from pathlib import Path

from publisher import publish
from submitter import submit_permalink
from validator import validate

def build_files(root: Path, assignment: str, values: dict) -> None:
    if not isinstance(assignment, str) or not assignment.strip() or assignment == "q-night-chart-server":
        raise ValueError("Missing exact chart assignment identifier.")
    ok, errors = validate(values)
    if not ok:
        raise ValueError("; ".join(errors))
    root.mkdir(parents=True, exist_ok=True)
    report = {"assignment": assignment.strip(), "values": values}
    (root / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    rows = "\n".join(f"- {date}: {value}" for date, value in sorted(values.items()))
    readme = (
        "# GA6 Night Chart Submission\n\n"
        f"Assignment: {assignment.strip()}\n\n"
        f"Extracted date/value pairs: {len(values)}\n\n"
        "## Values\n\n" + rows + "\n"
    )
    (root / "README.md").write_text(readme, encoding="utf-8")
    extract = "\n".join(f"{date}\t{value}" for date, value in sorted(values.items())) + "\n"
    (root / "extract.txt").write_text(extract, encoding="utf-8")

def publish_and_submit(root: Path, page, assignment_page_url: str, assignment: str, values: dict) -> dict:
    build_files(root, assignment, values)
    published = publish(root)
    submitted = submit_permalink(page, assignment_page_url, published["permalink"])
    return {"published": published, "submission": submitted}
