#!/usr/bin/env python3
"""Publish a validated GA6 submission to the current GitHub checkout."""
from __future__ import annotations
import json
import subprocess
from pathlib import Path

REQUIRED = ("report.json", "README.md", "extract.txt")

def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()

def publish(root: Path) -> dict:
    root = root.resolve()
    report_path = root / "report.json"
    if not report_path.exists():
        raise FileNotFoundError("report.json is missing; refusing to publish.")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if not report.get("assignment") or report.get("assignment") == "q-night-chart-server":
        raise ValueError("The exact chart assignment identifier is missing.")
    if not isinstance(report.get("values"), dict) or not report["values"]:
        raise ValueError("report.json has no extracted values.")
    missing = [name for name in REQUIRED if not (root / name).is_file()]
    if missing:
        raise FileNotFoundError("Required submission files missing: " + ", ".join(missing))
    branch = _git(root, "branch", "--show-current")
    if not branch:
        raise RuntimeError("Detached Git HEAD; refusing to publish.")
    _git(root, "add", *REQUIRED)
    status = _git(root, "status", "--porcelain")
    if not status:
        raise RuntimeError("No submission changes staged; refusing to create an empty commit.")
    _git(root, "commit", "-m", "Submit validated GA6 night chart report")
    _git(root, "push", "origin", branch)
    sha = _git(root, "rev-parse", "HEAD")
    url = f"https://github.com/24f2003391/TDS-GA6-Night-Chart/blob/{sha}/report.json"
    return {"commit": sha, "permalink": url, "branch": branch}
