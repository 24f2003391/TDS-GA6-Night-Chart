# TDS GA6 — Night Chart

## Run locally (Ubuntu / WSL2)

From this repository folder:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python monitor.py
```

A Chromium window opens. Sign in to the IITM exam site in that window if asked.
The monitor checks the GA6 chart question every 30 seconds.

When it detects a rendered chart candidate, it saves a local diagnostic folder
under `chart-inspection/` and stops. That folder is intentionally excluded
from Git because it may contain private page content.

## Important

- Keep the terminal and Chromium window running.
- Do not commit `.browser-profile/`, cookies, browser state, or captures.
- This is the monitoring and inspection stage. It does not yet extract revenue
  values, create the final `report.json`, or submit an answer. Those parts must
  be implemented after inspecting the actual chart's rendered structure and
  data format; the chart is not currently available in the supplied screenshot.
- WSL2 stops running when Windows is shut down or sleeps. It is suitable for
  testing, not unattended overnight monitoring.
