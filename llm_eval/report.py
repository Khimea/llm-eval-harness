"""Summaries and Markdown report."""

from __future__ import annotations

import math
from collections import defaultdict

from .runner import CaseResult


def _pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    return s[min(len(s) - 1, math.ceil(p * len(s)) - 1)]


def summarize(results: list[CaseResult], model_name: str,
              price_in_per_mtok: float = 0.0, price_out_per_mtok: float = 0.0) -> dict:
    total = len(results)
    passed = sum(r.passed for r in results)
    errors = sum(r.error is not None for r in results)
    lat = [r.latency_s for r in results]
    tin = sum(r.input_tokens for r in results)
    tout = sum(r.output_tokens for r in results)
    by_tag: dict[str, list[bool]] = defaultdict(list)
    for r in results:
        for t in r.tags:
            by_tag[t].append(r.passed)
    return {
        "model": model_name,
        "total": total,
        "passed": passed,
        "errors": errors,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "latency_p50_s": round(_pct(lat, 0.5), 4),
        "latency_p95_s": round(_pct(lat, 0.95), 4),
        "input_tokens": tin,
        "output_tokens": tout,
        "cost_usd": round(tin / 1e6 * price_in_per_mtok + tout / 1e6 * price_out_per_mtok, 6),
        "by_tag": {t: round(sum(v) / len(v), 4) for t, v in sorted(by_tag.items())},
        "failures": [
            {"id": r.id, "error": r.error, "failed_checks": r.failed_checks}
            for r in results if not r.passed
        ],
    }


def to_markdown(summary: dict) -> str:
    s = summary
    lines = [
        f"# LLM evaluation: `{s['model']}`", "",
        "| Metric | Value |", "|---|---|",
        f"| Cases | {s['total']} |",
        f"| Passed | {s['passed']} ({s['pass_rate']:.1%}) |",
        f"| Errors (after retries) | {s['errors']} |",
        f"| Latency p50 / p95 | {s['latency_p50_s']:.3f}s / {s['latency_p95_s']:.3f}s |",
        f"| Tokens in / out | {s['input_tokens']} / {s['output_tokens']} |",
        f"| Estimated cost | ${s['cost_usd']:.4f} |", "",
    ]
    if s["by_tag"]:
        lines += ["## Pass rate by tag", "", "| Tag | Pass rate |", "|---|---|"]
        lines += [f"| {t} | {v:.1%} |" for t, v in s["by_tag"].items()]
        lines.append("")
    if s["failures"]:
        lines += ["## Failures", ""]
        for f in s["failures"]:
            why = f["error"] or "; ".join(f["failed_checks"])
            lines.append(f"- `{f['id']}`: {why}")
        lines.append("")
    return "\n".join(lines)
