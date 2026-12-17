# TDS GA6 — Night Chart

## This chart report

The root-level `report.json` contains the assignment ID and the 12 date-code revenue values for the chart identified as `d15822771c083bbf7eee50b4`.

The values were transcribed from the chart's embedded digit images after inspecting the page source. See `extract.txt` for reproducible inspection instructions and the transcription record.

## Update and run the autonomous agent (Ubuntu / WSL2)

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

When the chart opens, the agent attempts to:

1. Open the authenticated `/questionData` URL.
2. Save the raw response body, rendered HTML/text, screenshot and SVG.
3. Capture JSON and `/questionData` network responses.
4. Inspect chart-point elements and visible tooltips.
5. Read date/value series from captured JSON and tooltip evidence.
6. Send chart evidence to Gemini (if configured).
7. Validate candidate date codes and integer values.
8. Generate the required files, commit and push them, then submit the commit permalink when its checks pass.

The capture directory is local and git-ignored.

## Gemini configuration

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Never commit `.env`.

## Reliability note

The autonomous extraction path is not guaranteed to identify every chart implementation correctly. Verify the grader's response after submission. Do not treat a successful GitHub push as proof of a correct grade.

## Keep private

Never commit `.env`, `.browser-profile/`, `chart-inspection/`, cookies, tokens or screenshots containing private account information. Keep the laptop awake and connected while monitoring.
