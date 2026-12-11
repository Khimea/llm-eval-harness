"""Deterministic checks applied to a model output."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass


@dataclass
class CheckResult:
    type: str
    passed: bool
    detail: str = ""


_FENCE = re.compile(r"^```[a-zA-Z0-9]*\s*\n(.*?)\n?```$", re.DOTALL)


def _json_obj(text: str):
    """Parse JSON, tolerating a single Markdown code fence around it (models often add one)."""
    t = text.strip()
    m = _FENCE.match(t)
    return json.loads(m.group(1) if m else t)


def run_checks(text: str, checks: list[dict]) -> list[CheckResult]:
    results: list[CheckResult] = []
    for c in checks:
        kind, value = c["type"], c.get("value")
        try:
            if kind == "exact":
                ok = text.strip() == str(value).strip()
            elif kind == "contains":
                ok = str(value).lower() in text.lower()
            elif kind == "not_contains":
                ok = str(value).lower() not in text.lower()
            elif kind == "regex":
                ok = re.search(str(value), text) is not None
            elif kind == "max_words":
                ok = len(text.split()) <= int(value)
            elif kind == "json_valid":
                _json_obj(text)
                ok = True
            elif kind == "json_keys":
                obj = _json_obj(text)
                ok = isinstance(obj, dict) and all(k in obj for k in value)
            else:
                raise ValueError(f"unknown check type {kind!r}")
            results.append(CheckResult(kind, ok, "" if ok else f"expected {kind}: {value!r}"))
        except (json.JSONDecodeError, ValueError) as e:
            results.append(CheckResult(kind, False, f"{type(e).__name__}: {e}"))
    return results
