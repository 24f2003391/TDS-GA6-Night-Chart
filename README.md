# TDS GA6 — Night Chart

## Update and run (Ubuntu / WSL2)

```bash
git pull origin main
source .venv/bin/activate
pip install -r requirements.txt
python -m py_compile monitor.py extractor.py gemini_solver.py validator.py publisher.py submitter.py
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
7. Includes guarded GitHub publishing and authenticated submission helper modules; these are not yet connected to the live extraction path.
7. Validates candidate date codes and integer values.

The capture directory is local and git-ignored.

## Gemini configuration

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Never commit `.env`.

## Current limitation — not yet submission-ready

This is still an extraction and evidence-capture build. It does **not** yet:
- reliably identify every possible chart point for every chart library;
- prove complete date coverage against the live chart's expected date list;
- confirm the exact assignment identifier from the live chart;
- publish the three final files to GitHub;
- submit the commit permalink or verify the grader response.

It deliberately does not generate a submission report from an unconfirmed candidate or use the question's HTML element ID as the assignment identifier. The live chart response is needed to finish the chart-specific parser and end-to-end test.

## Keep private

Never commit `.env`, `.browser-profile/`, `chart-inspection/`, cookies, tokens or screenshots containing private account information. Keep the laptop awake and connected while monitoring.
