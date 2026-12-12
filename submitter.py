#!/usr/bin/env python3
"""Submit a commit permalink through the authenticated assignment page."""
from __future__ import annotations
from urllib.parse import urlparse, parse_qs

def submit_permalink(page, assignment_page_url: str, permalink: str) -> dict:
    query = parse_qs(urlparse(assignment_page_url).query)
    email = (query.get("email") or [""])[0]
    quiz_sign = (query.get("quizSign") or [""])[0]
    if not email or not quiz_sign:
        raise RuntimeError("Assignment page URL is missing required authenticated query parameters.")
    result = page.evaluate(
        """async ({email, quizSign, url}) => {
          const response = await fetch('/night-chart-submit', {
            method: 'POST',
            credentials: 'include',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email, quizSign, url})
          });
          const text = await response.text();
          let data;
          try { data = JSON.parse(text); } catch { data = {raw: text}; }
          return {httpStatus: response.status, ok: response.ok, data};
        }""",
        {"email": email, "quizSign": quiz_sign, "url": permalink},
    )
    if not result.get("ok"):
        raise RuntimeError(f"Submission HTTP {result.get('httpStatus')}: {result.get('data')}")
    return result
