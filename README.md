# llm-eval-harness

A small, dependency-free harness to **evaluate LLM outputs and block regressions in CI**.

Most LLM demos show that something *works*. This project shows how to know **whether it still works** after you change a prompt, a model or a retrieval step: run a fixed set of cases, measure, compare against a baseline, and fail the build if quality drops.

> Built by a QA automation lead moving into AI engineering. The same ideas as regression testing, applied to non-deterministic systems.

## Features

- **Deterministic checks** per case: `exact`, `contains`, `not_contains`, `regex`, `max_words`, `json_valid`, `json_keys`.
- **Async runner** with bounded concurrency, per-call timeout and retries with exponential backoff. One failing call never takes down the run.
- **Metrics**: pass rate, pass rate by tag, latency p50/p95, token usage and estimated cost.
- **Regression gate**: compare a run with a stored baseline; exit code `1` if the pass rate drops or new cases start failing.
- **Pluggable models**: a deterministic `FakeModel` for tests and demos, plus thin adapters for Anthropic and OpenAI.
- **Zero runtime dependencies** (Python standard library only). Provider SDKs are optional extras.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                      # 15 tests

# Baseline from a "good" model, then compare a regressed one
llm-eval run examples/cases.jsonl --model fake:examples/answers_good.json --out reports/baseline.json
llm-eval run examples/cases.jsonl --model fake:examples/answers_regressed.json --baseline reports/baseline.json
```

Output of the second command (real run):

```text
| Metric | Value |
|---|---|
| Cases | 7 |
| Passed | 2 (28.6%) |
...
## Pass rate by tag
| Tag | Pass rate |
|---|---|
| factual | 33.3% |
| format | 50.0% |
| reasoning | 0.0% |
| safety | 0.0% |

FAIL: pass rate 100.0% -> 28.6% (drop 71.4% > allowed 2.0%)
```

The process exits with code `1`, so a CI job fails.

## Dataset format

One JSON object per line (`examples/cases.jsonl`):

```json
{"id": "json-user",
 "prompt": "Return a JSON object with keys name and age for Ana, 30.",
 "checks": [{"type": "json_valid"}, {"type": "json_keys", "value": ["name", "age"]}],
 "tags": ["format"]}
```

## Using a real model

```bash
pip install -e ".[anthropic]"   # or ".[openai]"
export ANTHROPIC_API_KEY=...    # never commit keys
llm-eval run examples/cases.jsonl --model anthropic:<model-id> --price-in 3 --price-out 15 --out reports/run.json
```

> **Status:** the Anthropic and OpenAI adapters are thin wrappers over the official SDKs and have **not yet been exercised against the live APIs** in this repository's CI. Everything else (runner, checks, report, gate, CLI) is covered by tests using the fake model.

## Design decisions

- **Deterministic checks first.** They are cheap, reproducible and explain *why* a case failed. LLM-as-judge is on the roadmap, but it should sit on top of a solid deterministic base.
- **Retries and timeouts live in the runner, not in the adapters**, so every provider behaves the same way and failures are reported per case.
- **Errors are results, not exceptions.** A timeout or API error becomes a failed case with the error message, so one bad call does not hide the rest of the report.
- **The gate looks at pass rate *and* new failures**, because a stable average can hide one case that broke while another got fixed.

## Roadmap

- [ ] LLM-as-judge check with a rubric and its own calibration set
- [ ] Retrieval metrics (hit@k, MRR) for RAG pipelines
- [ ] Tool-call assertions for agents (which tool, with which arguments)
- [ ] Tracing export (OpenTelemetry / Phoenix)
- [ ] HTML report

## Project layout

```text
llm_eval/   checks.py  runner.py  models.py  report.py  gate.py  cli.py
tests/      15 tests (checks, async runner, report, gate, CLI end to end)
examples/   dataset and fake-model answers (good and regressed)
```

## License

MIT
