"""Async runner: bounded concurrency, per-call timeout and retries with backoff."""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from .checks import run_checks
from .models import Model


@dataclass
class Case:
    id: str
    prompt: str
    checks: list[dict]
    tags: list[str] = field(default_factory=list)


@dataclass
class CaseResult:
    id: str
    passed: bool
    output: str = ""
    failed_checks: list[str] = field(default_factory=list)
    latency_s: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    attempts: int = 1
    error: str | None = None
    tags: list[str] = field(default_factory=list)


def load_cases(path: str | Path) -> list[Case]:
    cases = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            d = json.loads(line)
            cases.append(Case(d["id"], d["prompt"], d["checks"], d.get("tags", [])))
        except (json.JSONDecodeError, KeyError) as e:
            raise ValueError(f"{path}:{n}: invalid case ({e})") from e
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate case ids in dataset")
    return cases


async def _run_one(case: Case, model: Model, sem: asyncio.Semaphore,
                   timeout: float, retries: int, backoff: float) -> CaseResult:
    attempts = 0
    last_error = ""
    async with sem:
        start = time.perf_counter()
        for attempt in range(retries + 1):
            attempts = attempt + 1
            try:
                async with asyncio.timeout(timeout):
                    resp = await model.generate(case.prompt)
                results = run_checks(resp.text, case.checks)
                failed = [f"{r.type}: {r.detail}" for r in results if not r.passed]
                return CaseResult(case.id, not failed, resp.text, failed,
                                  time.perf_counter() - start, resp.input_tokens,
                                  resp.output_tokens, attempts, None, case.tags)
            except Exception as e:  # noqa: BLE001 - any provider error is a retryable failure
                last_error = f"{type(e).__name__}: {e}"
                if attempt < retries:
                    await asyncio.sleep(backoff * (2 ** attempt))
        return CaseResult(case.id, False, "", [], time.perf_counter() - start,
                          attempts=attempts, error=last_error, tags=case.tags)


async def run_cases(cases: list[Case], model: Model, concurrency: int = 5,
                    timeout: float = 30.0, retries: int = 2, backoff: float = 0.5) -> list[CaseResult]:
    sem = asyncio.Semaphore(concurrency)
    return await asyncio.gather(*(_run_one(c, model, sem, timeout, retries, backoff) for c in cases))
