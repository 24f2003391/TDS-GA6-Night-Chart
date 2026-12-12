# TDS GA6 — Night Chart

## Local setup (Ubuntu / WSL2)

From the repository folder:

```bash
git pull
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
cp .env.example .env
nano .env
```

Put your Gemini API key after `GEMINI_API_KEY=` in `.env`. Save and exit.
The key stays local; `.env` is git-ignored.

Then run:

```bash
python -m py_compile monitor.py extractor.py gemini_solver.py validator.py
python monitor.py
```

Chromium opens the IITM assignment page. Sign in in that window if asked.

## Current implementation

- Monitors the assignment page's own status poll.
- Opens the authenticated `/questionData` link when the question becomes active.
- Saves HTML, text, screenshot and SVG diagnostics locally.
- Searches structured JSON and embedded script data for date/value pairs.
- Uses Gemini as a fallback reader when `GEMINI_API_KEY` is configured.
- Validates the candidate date codes and whole-dollar values.
- Writes a local `draft_report.json` only when the basic structural validation passes.

## Important status

This is an **extraction prototype, not yet the unattended submission agent**.
It does not yet independently cross-check every value against chart tooltips,
publish the three required files to GitHub, submit the permalink, or verify the
grader's score. Do not treat `draft_report.json` as a verified answer.

The live chart response is needed to finish and test chart-specific extraction.
The program captures that response automatically when the assignment opens;
you do not need to inspect it manually during normal operation.

## Keep private

- Never commit `.env`, `.browser-profile/`, `chart-inspection/`, cookies or tokens.
- Do not share browser profile files or API keys.
- Keep the laptop awake and connected while monitoring.
