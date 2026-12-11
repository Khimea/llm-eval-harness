"""Regression gate: compare a run to a stored baseline."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GateResult:
    ok: bool
    message: str


def compare(current: dict, baseline: dict, max_drop: float = 0.02) -> GateResult:
    """Fail if the pass rate dropped more than `max_drop` (absolute) or new failures appeared."""
    drop = baseline["pass_rate"] - current["pass_rate"]
    new_failures = sorted({f["id"] for f in current["failures"]} - {f["id"] for f in baseline["failures"]})
    if drop > max_drop:
        return GateResult(False, f"FAIL: pass rate {baseline['pass_rate']:.1%} -> {current['pass_rate']:.1%} "
                                 f"(drop {drop:.1%} > allowed {max_drop:.1%})")
    if new_failures:
        return GateResult(False, f"FAIL: {len(new_failures)} new failing case(s): {', '.join(new_failures)}")
    return GateResult(True, f"OK: pass rate {current['pass_rate']:.1%} (baseline {baseline['pass_rate']:.1%})")
