import asyncio

import pytest

from llm_eval.models import FakeModel
from llm_eval.runner import Case, load_cases, run_cases

CASE = Case("c1", "q", [{"type": "contains", "value": "ok"}], ["t"])


def run(cases, model, **kw):
    return asyncio.run(run_cases(cases, model, backoff=0.001, **kw))


def test_passing_and_failing_case():
    model = FakeModel({"q": "all ok"})
    good, = run([CASE], model)
    assert good.passed and good.tags == ["t"] and good.attempts == 1
    bad, = run([CASE], FakeModel({"q": "nope"}))
    assert not bad.passed and "contains" in bad.failed_checks[0]


def test_retries_recover_from_transient_failures():
    model = FakeModel({"q": "ok"}, fail_first=2)
    r, = run([CASE], model, retries=2)
    assert r.passed and r.attempts == 3 and model.calls == 3


def test_error_is_reported_after_retries_exhausted():
    model = FakeModel({"q": "ok"}, fail_first=10)
    r, = run([CASE], model, retries=1)
    assert not r.passed and r.attempts == 2 and "ConnectionError" in r.error


def test_timeout_counts_as_error():
    model = FakeModel({"q": "ok"}, delay=0.2)
    r, = run([CASE], model, timeout=0.01, retries=0)
    assert not r.passed and "TimeoutError" in r.error


def test_concurrency_is_bounded():
    cases = [Case(f"c{i}", "q", [], []) for i in range(12)]
    model = FakeModel({"q": "ok"}, delay=0.01)
    results = run(cases, model, concurrency=3)
    assert len(results) == 12 and all(r.passed for r in results)
    assert model.max_active == 3


def test_load_cases_rejects_duplicates_and_bad_lines(tmp_path):
    f = tmp_path / "c.jsonl"
    f.write_text('{"id":"a","prompt":"p","checks":[]}\n{"id":"a","prompt":"p","checks":[]}\n')
    with pytest.raises(ValueError, match="duplicate"):
        load_cases(f)
    f.write_text('{"id":"a"}\n')
    with pytest.raises(ValueError, match="invalid case"):
        load_cases(f)
