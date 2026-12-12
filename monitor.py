#!/usr/bin/env python3
"""Watch the GA6 chart question and save a local diagnostic when it opens.

This first-stage monitor deliberately does not guess chart values. It captures
the rendered chart and relevant DOM so extraction can be built against the
actual chart implementation.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

ASSIGNMENT_URL = "https://exam.sanand.workers.dev/tds-2026-09-ga6"
QUESTION_TITLE = "The chart without a CSV"
POLL_SECONDS = 30
PROFILE_DIR = Path(".browser-profile")
OUTPUT_DIR = Path("chart-inspection")


def safe_url(url: str) -> str:
    """Remove query strings and fragments; they may contain private tokens."""
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def inspect_question(page) -> dict:
    """Read the rendered page and identify the chart question robustly."""
    body = page.locator("body").inner_text(timeout=15000)
    normalized = " ".join(body.split()).casefold()
    title_key = " ".join(QUESTION_TITLE.split()).casefold()
    pos = normalized.find(title_key)

    if pos < 0:
        return {
            "question_found": False,
            "status": "question_not_found",
            "page_title": page.title(),
            "text_excerpt": body[:1800],
            "chart_nodes": [],
        }

    # Find the actual question heading/panel. Use a text locator only after
    # the body check, and tolerate different markup used by the assignment UI.
    question_html = ""
    try:
        question = page.get_by_text(QUESTION_TITLE, exact=False).first
        question_html = question.evaluate(
            """el => {
              let node = el;
              for (let i = 0; i < 10 && node.parentElement; i++) {
                node = node.parentElement;
                const text = node.innerText || "";
                if (text.includes("Refresh status") ||
                    text.includes("No chart currently available")) break;
              }
              return node.outerHTML;
            }"""
        )
    except Exception:
        pass

    chart_nodes = page.locator(
        "svg, canvas, iframe, [class*='plotly'], [class*='chart'], "
        "[role='img'][aria-label*='chart' i]"
    ).evaluate_all(
        """nodes => nodes.map((el, index) => ({
          index,
          tag: el.tagName.toLowerCase(),
          id: el.id || "",
          className: typeof el.className === "string" ? el.className : "",
          ariaLabel: el.getAttribute("aria-label") || "",
          title: el.getAttribute("title") || "",
          width: el.getAttribute("width") || el.clientWidth || null,
          height: el.getAttribute("height") || el.clientHeight || null
        }))"""
    )

    title_pos = body.casefold().find(QUESTION_TITLE.casefold())
    excerpt = body[title_pos : title_pos + 2600] if title_pos >= 0 else body[:2600]
    unavailable = "no chart currently available" in normalized
    visible_chart_nodes = [
        node for node in chart_nodes
        if (node.get("width") or 0) and (node.get("height") or 0)
    ]
    candidate = not unavailable and bool(visible_chart_nodes)

    return {
        "question_found": True,
        "status": "chart_candidate" if candidate else ("not_open" if unavailable else "waiting"),
        "text_excerpt": excerpt,
        "chart_nodes": chart_nodes,
        "question_html": question_html,
    }


def save_capture(page, snapshot: dict, observed_requests: list[str]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = OUTPUT_DIR / stamp
    folder.mkdir(parents=True, exist_ok=True)

    (folder / "question.html").write_text(
        snapshot.get("question_html", ""), encoding="utf-8"
    )
    (folder / "question.txt").write_text(
        snapshot.get("text_excerpt", ""), encoding="utf-8"
    )
    (folder / "page.png").write_bytes(page.screenshot(full_page=True))
    (folder / "metadata.json").write_text(
        json.dumps(
            {
                "captured_at_utc": stamp,
                "page_title": page.title(),
                "page_url": safe_url(page.url),
                "status": snapshot["status"],
                "chart_nodes": snapshot.get("chart_nodes", []),
                "relevant_request_urls": sorted(set(observed_requests)),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return folder


def main() -> None:
    print("GA6 chart monitor")
    print(f"Assignment: {ASSIGNMENT_URL}")
    print(f"Polling interval: {POLL_SECONDS} seconds")
    print()
    print("A Chromium window will open. Sign in there if needed.")
    print("Keep this terminal and browser running.")
    print("Browser profile and captures stay local and are git-ignored.")
    print()

    OUTPUT_DIR.mkdir(exist_ok=True)
    observed_requests: list[str] = []

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1440, "height": 1000},
        )
        page = context.pages[0] if context.pages else context.new_page()

        def record_request(request) -> None:
            url = request.url.lower()
            if any(word in url for word in ("chart", "plot", "data", "api")):
                observed_requests.append(safe_url(request.url))

        page.on("request", record_request)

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
        print("The monitor will begin checking automatically.")
        print()

        try:
            while True:
                snapshot = inspect_question(page)
                now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
                print(f"[{now}] {snapshot['status']}")

                if snapshot["status"] == "question_not_found":
                    print("Page title:", snapshot.get("page_title", ""))
                    print("Visible text:", snapshot.get("text_excerpt", "")[:500])
                    print("If this is the sign-in page, sign in in Chromium.")

                if snapshot["status"] == "chart_candidate":
                    folder = save_capture(page, snapshot, observed_requests)
                    print()
                    print("A chart candidate was detected.")
                    print(f"Local diagnostic saved to: {folder}")
                    print("Do not upload this folder; it may contain private page data.")
                    print("Share the question.txt, question.html and metadata.json contents.")
                    break

                time.sleep(POLL_SECONDS)
                page.reload(wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(1500)

        except KeyboardInterrupt:
            print("\nStopped by user.")
        except Exception as exc:
            print(f"Monitoring stopped after an error: {type(exc).__name__}: {exc}")
        finally:
            context.close()


if __name__ == "__main__":
    main()
