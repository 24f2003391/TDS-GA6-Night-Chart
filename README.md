# TDS GA6 — Night Chart

## Update and run (Ubuntu / WSL2)

```bash
git pull origin main
source .venv/bin/activate
pip install -r requirements.txt
python -m py_compile monitor.py extractor.py gemini_solver.py validator.py publisher.py submitter.py submission.py
python -m unittest -v test_extractor.py
python monitor.py
```

Chromium opens the IITM assignment page. Sign in there if asked.

## What the current build does

When the chart opens, the agent now:

1. Opens the authenticated `/questionData` URL.
2. Saves the raw response body, rendered HTML/text, screenshot and SVG.
3. Captures JSON and `/questionData` network responses.
4. Hovers common SVG chart-point elements and records visible tooltips.
5. Reads date/value series from captured JSON and tooltip evidence.
6. Sends the chart screenshot, assignment screenshot, page text and tooltip evidence to Gemini (if configured).
7. Validates candidate date codes and integer values.
8. If Gemini identifies the assignment ID and the candidates are not ambiguous, generates the three required files, commits and pushes them, then submits the commit permalink.

The capture directory is local and git-ignored.

## Gemini configuration

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Never commit `.env`.

## Current limitation — not yet submission-ready

This is an integrated first end-to-end attempt, but it is **not yet proven reliable**. It does not yet:
- reliably identify every possible chart point for every chart library;
- prove complete date coverage against the live chart's expected date list;
- independently verify the assignment identifier Gemini reads;
- automatically correct an incorrect extraction and retry the grader.

It refuses to submit if the assignment ID is missing or equally ranked data candidates disagree. The live chart response is still needed to test whether extraction covers the actual chart.

## Keep private

Never commit `.env`, `.browser-profile/`, `chart-inspection/`, cookies, tokens or screenshots containing private account information. Keep the laptop awake and connected while monitoring.
