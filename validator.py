#!/usr/bin/env python3
"""Strict validation for the GA6 report structure."""
from __future__ import annotations
import re

def validate(values: dict) -> tuple[bool, list[str]]:
    errors = []
    if not isinstance(values, dict) or not values:
        return False, ["values must be a non-empty object"]
    for date, value in values.items():
        if not re.fullmatch(r"D\d{2}", str(date)):
            errors.append(f"invalid date code: {date!r}")
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(f"{date}: value must be a whole-dollar integer")
        elif value < 0:
            errors.append(f"{date}: revenue cannot be negative")
    if len(values) != len(set(values)):
        errors.append("duplicate date codes")
    return not errors, errors
