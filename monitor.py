#!/usr/bin/env python3
"""Watch GA6 using the page's own 30-second status poll and capture questionData.

The assignment source shows that the active chart is exposed through a
/questionData link. This monitor waits for that link rather than guessing from
SVG/canvas elements on the assignment page.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from dotenv import load_dotenv
from extractor import extract_structured
from gemini_solver import solve_with_gemini
from validator import validate
from submission import publish_and_submit

load_dotenv()

ASSIGNMENT_URL = "https://exam.sanand.workers.dev/tds-2026-09-ga6"
QUESTION_ID = "q-night-chart-server"
QUESTION_TITLE = "The chart without a CSV"
PROFILE_DIR = Path(".browser-profile")
OUTPUT_DIR = Path("chart-inspection")


def safe_url(url: str) -> str:
    """Remove query strings and fragments; they may contain private tokens."""
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def inspect_question(page) -> dict:
    """Read the question's own status element and active questionData link."""
    body = page.locator("body").inner_text(timeout=15000)
    if QUESTION_TITLE.casefold() not in body.casefold():
        return {
            "status": "question_not_found",
            "text_excerpt": body[:1800],
            "status_text": "",
            "data_href": None,
        }

    status_text = ""
    try:
        status_text = page.locator(f"#{QUESTION_ID}-status").inner_text(timeout=2000)
    except Exception:
        pass

    data_href = None
    try:
        link = page.locator(f"#{QUESTION_ID}-controls a[href*='/questionData']").first
        if link.count() and link.is_visible():
            data_href = link.get_attribute("href")
    except Exception:
        pass

    active = bool(data_href) and status_text.strip().casefold().startswith("open now")
    return {
        "status": "chart_open" if active else "not_open",
        "text_excerpt": body[:2600],
        "status_text": status_text,
        "data_href": data_href,
    }


def probe_chart_tooltips(page) -> list[dict]:
    """Hover common SVG chart point elements and record visible tooltip text."""
    records = []
    selectors = ["svg circle", "svg [data-point-index]", ".highcharts-point", ".recharts-dot", ".plotly .point", "[role=graphics-symbol]"]
    seen = set()
    for selector in selectors:
        try:
            count = min(page.locator(selector).count(), 500)
            for index in range(count):
                locator = page.locator(selector).nth(index)
                try:
                    if not locator.is_visible():
                        continue
                    box = locator.bounding_box(timeout=1000)
                    if not box or box["width"] <= 0 or box["height"] <= 0:
                        continue
                    key = (round(box["x"] + box["width"]/2), round(box["y"] + box["height"]/2))
                    if key in seen:
                        continue
                    seen.add(key)
                    page.mouse.move(*key)
                    page.wait_for_timeout(100)
                    tips = page.locator("[role=tooltip], .highcharts-tooltip, .plotly .hoverlayer, .recharts-tooltip-wrapper, [class*=tooltip]").all_inner_texts()
                    tips = [t.strip() for t in tips if t.strip()]
                    if tips:
                        records.append({"selector": selector, "index": index, "tooltip": tips})
                except Exception:
                    continue
        except Exception:
            continue
    return records

def save_capture(context, assignment_page, snapshot: dict) -> Path:
    """Open the authenticated questionData link and preserve its actual response."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = OUTPUT_DIR / stamp
    folder.mkdir(parents=True, exist_ok=True)

    data_url = urljoin(assignment_page.url, snapshot["data_href"])
    chart_page = context.new_page()
    response = None
    network_payloads = []

    def capture_response(resp):
        try:
            request_url = resp.url
            content_type = resp.headers.get("content-type", "").lower()
            if "/questionData" in request_url or "json" in content_type:
                body = resp.body()
                if body and len(body) <= 15000000:
                    network_payloads.append({
                        "url": safe_url(request_url),
                        "status": resp.status,
                        "content_type": content_type,
                        "body": body.decode("utf-8", errors="replace"),
                    })
        except Exception:
            pass

    chart_page.on("response", capture_response)
    try:
        response = chart_page.goto(
            data_url, wait_until="domcontentloaded", timeout=60000
        )
        chart_page.wait_for_timeout(2000)
        tooltip_records = probe_chart_tooltips(chart_page)
        (folder / "tooltips.json").write_text(json.dumps(tooltip_records, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            (folder / "assignment_page.txt").write_text(assignment_page.locator("body").inner_text(timeout=10000), encoding="utf-8")
        except Exception:
            pass
        html = chart_page.content()
        try:
            text = chart_page.locator("body").inner_text(timeout=10000)
        except Exception:
            text = ""

        (folder / "question_data.html").write_text(html, encoding="utf-8")
        (folder / "question_data.txt").write_text(text, encoding="utf-8")
        if response is not None:
            try:
                raw_body = response.body()
                (folder / "question_data_response.bin").write_bytes(raw_body)
                (folder / "question_data_response.txt").write_text(raw_body.decode("utf-8", errors="replace"), encoding="utf-8")
            except Exception:
                pass
        for index, item in enumerate(network_payloads):
            (folder / f"network_{index:03d}.json").write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
        (folder / "chart.png").write_bytes(chart_page.screenshot(full_page=True))

        svg_data = chart_page.locator("svg").evaluate_all(
            """nodes => nodes.map((el, index) => ({
              index, outerHTML: el.outerHTML
            }))"""
        )
        (folder / "svg.json").write_text(
            json.dumps(svg_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (folder / "assignment_page.png").write_bytes(
            assignment_page.screenshot(full_page=True)
        )

        metadata = {
            "captured_at_utc": stamp,
            "assignment_page_title": assignment_page.title(),
            "assignment_page_url": safe_url(assignment_page.url),
            "question_status": snapshot["status_text"],
            "question_data_url": safe_url(data_url),
            "question_data_http_status": response.status if response else None,
            "question_data_content_type": (
                response.headers.get("content-type") if response else None
            ),
            "chart_page_title": chart_page.title(),
            "chart_page_url": safe_url(chart_page.url),
            "captured_network_responses": len(network_payloads),
        }
        (folder / "metadata.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
        return folder
    finally:
        chart_page.close()


def main() -> None:
    print("GA6 chart monitor + questionData capture")
    print(f"Assignment: {ASSIGNMENT_URL}")
    print("The assignment page performs its own status check every 30 seconds.")
    print("This script watches that status and captures questionData when active.")
    print("A Chromium window will open. Sign in there if needed.")
    print("Keep this terminal, browser, laptop and internet connection running.")
    print("Browser profile and chart-inspection captures stay local and git-ignored.")
    print()

    OUTPUT_DIR.mkdir(exist_ok=True)

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1440, "height": 1000},
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            page.goto(
                ASSIGNMENT_URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )
            page.wait_for_timeout(3000)
        except PlaywrightTimeoutError:
            print("Page load timed out; the browser is still open.")

        print("If a sign-in page appears, complete sign-in in Chromium.")
        print("Waiting for the page's built-in 30-second status polling.")
        print()

        last_status = None
        try:
            while True:
                snapshot = inspect_question(page)
                now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
                status = snapshot["status"]
                if status != last_status:
                    print(f"[{now}] {status}: {snapshot.get('status_text', '')}")
                    last_status = status

                if status == "question_not_found":
                    print("Visible text:", snapshot.get("text_excerpt", "")[:500])
                    print("If this is the sign-in page, sign in in Chromium.")

                if status == "chart_open":
                    print()
                    print("Chart is open. Capturing the authenticated questionData page...")
                    folder = save_capture(context, page, snapshot)
                    print(f"Capture saved locally: {folder}")
                    print("Running automatic structured-data extraction...")
                    structured = extract_structured(folder)
                    ai_result = solve_with_gemini(folder)
                    (folder / "extraction.json").write_text(
                        json.dumps({"structured": structured, "gemini": ai_result},
                                   ensure_ascii=False, indent=2), encoding="utf-8"
                    )

                    values = {}
                    if structured.get("status") == "candidate_found":
                        values = structured.get("values", {})
                    elif ai_result.get("status") == "candidate_found":
                        values = ai_result.get("data", {}).get("values", {})

                    valid, errors = validate(values)
                    if valid:
                        assignment = None
                        if ai_result.get("status") == "candidate_found":
                            assignment = ai_result.get("data", {}).get("assignment")
                        if structured.get("ambiguous"):
                            print("Multiple equally sized data candidates disagree; refusing submission.")
                        elif not assignment or not isinstance(assignment, str):
                            print("Values were extracted, but Gemini did not identify the chart assignment ID.")
                            print("Refusing to publish or submit an incomplete report.")
                        else:
                            print(f"Validated {len(values)} date/value pairs.")
                            print("Publishing the three required files to GitHub...")
                            outcome = publish_and_submit(
                                Path.cwd(), page, page.url, assignment, values
                            )
                            print("GitHub commit:", outcome["published"]["commit"])
                            print("Submitted permalink:", outcome["published"]["permalink"])
                            print("Grader response:", json.dumps(outcome["submission"]["data"], ensure_ascii=False))
                    else:
                        print("No safe report generated.")
                        print("Validation:", "; ".join(errors) if errors else structured.get("status"))
                        print("Diagnostics were saved locally.")
                    break

                # The assignment page itself calls /night-chart-status every 30s.
                # Check the DOM frequently so we react as soon as it reveals the link.
                time.sleep(2)

        except KeyboardInterrupt:
            print("\nStopped by user.")
        except Exception as exc:
            print(f"Monitoring stopped after an error: {type(exc).__name__}: {exc}")
        finally:
            context.close()


if __name__ == "__main__":
    main()
