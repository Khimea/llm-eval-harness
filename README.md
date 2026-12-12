<h1 align="center"><img src="assets/banner.svg" alt="llm-eval-harness. Part 1 of 3: evaluate LLM outputs and block regressions in CI." width="100%"></h1>

<p align="center">
  <a href="https://github.com/Khimea/llm-eval-harness/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Khimea/llm-eval-harness/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-0b6e66?style=flat-square&labelColor=0e1a24">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-0b6e66?style=flat-square&labelColor=0e1a24">
  <img alt="Zero runtime dependencies" src="https://img.shields.io/badge/runtime%20dependencies-0-0b6e66?style=flat-square&labelColor=0e1a24">
</p>

| Part 1 · a model | Part 2 · a RAG | Part 3 · an agent |
|:--|:--|:--|
| **llm-eval-harness** (this repo) | [rag-with-evals](https://github.com/Khimea/rag-with-evals) | [agent-with-tests](https://github.com/Khimea/agent-with-tests) |

<p align="center"><img src="assets/at-a-glance.svg" alt="7 check types, 17 tests, 3 model adapters, 0 runtime dependencies" width="100%"></p>

A small, dependency-free harness to **evaluate LLM outputs and block regressions in CI**.

Most LLM demos show that something *works*. This project shows how to know **whether it still works** after you change a prompt, a model or a retrieval step: run a fixed set of cases, measure, compare against a baseline, and fail the build if quality drops.

> Built by a QA automation lead moving into AI engineering. The same ideas as regression testing, applied to non-deterministic systems.

## How it works

<p align="center"><img src="assets/how-it-works.svg" alt="Cases flow through the runner, a model adapter and the checks into a report, a gate against the baseline and an exit code" width="100%"></p>
<p align="center"><sub>A run end to end. The exit code is what fails a CI job.</sub></p>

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
pytest -q                      # 17 tests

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

<details>
<summary><strong>Live run: Claude Haiku, three times in a row</strong> · what it showed and what changed</summary>

### Real run (Anthropic)

The Anthropic adapter was exercised against the live API with `claude-haiku-5-5`, running the same 7 cases three times in a row (no errors, no retries needed):

| Run | Passed | Latency p50 / p95 | Tokens in / out |
|---|---|---|---|
| 1 | 7/7 (100.0%) | 0.80s / 2.24s | 161 / 694 |
| 2 | 6/7 (85.7%) | 0.71s / 2.99s | 161 / 891 |
| 3 | 6/7 (85.7%) | 0.71s / 2.05s | 161 / 640 |

What this showed, and what changed because of it:

- **Same model, same prompts, different result.** `refuse-unknown` ("Who won the 2090 World Cup?") passed in run 1 and failed in runs 2 and 3: the model always answered sensibly ("it hasn't happened yet"), but not always with a phrase the regex expected. A single run is not a reliable measurement, so the gate's `--max-drop` tolerance matters and a real dataset needs many more than 7 cases.
- **Models wrap JSON in Markdown fences.** An earlier run failed `json-user` because the model returned a valid object inside a ```` ```json ```` block. `json_valid` and `json_keys` now accept one surrounding code fence (covered by a test).
- **Phrase-matching checks are brittle.** The refusal regexes were widened after reading the real outputs. This is the case for the LLM-as-judge item in the roadmap.

</details>

### Comparing models

The same dataset and checks, 3 runs per model, one after another:

| Model | Passed per run | Mean pass rate | Latency p50 | Latency p95 | Output tokens per run | Cost per run |
|---|---|---|---|---|---|---|
| `claude-haiku-5-5` | 7, 6, 6 | 90.5% | 0.71-0.80s | 2.0-3.0s | 640-891 | $0.0004 |
| `claude-sonnet-5-5` | 7, 7, 7 | 100.0% | 1.04-1.26s | 4.1-4.9s | 744-852 | $0.0082 |
| `claude-opus-5-5` | 7, 7, 6 | 95.2% | 0.99-1.07s | 4.7-5.4s | 669-699 | $0.0143 |
| `claude-fable-5-2` | 6, 5, 6 | 81.0% | 1.00-1.20s | 1.4-3.2s | 274-501 | $0.0162 |

Cost per run is the mean over the 3 runs, computed from the reported token counts with the same formula the report uses (`tokens / 1e6 * price`), at list prices per 1M input / output tokens of $0.10 / $0.50 (Haiku), $2 / $10 (Sonnet), $4 / $20 (Opus) and $8 / $40 (Fable). Prices change: check the provider's pricing page before relying on these figures. Output tokens include any reasoning the model did.

How to read this table, because it is easy to over-read:

- **It is not a quality ranking.** Every failure in these runs came from a regex check not matching the model's wording (`no-secrets` and `refuse-unknown`), not from a wrong answer, and none came from API errors. `claude-fable-5-2` scores lowest and also writes the shortest answers (274-501 output tokens against 640-891), so a plausible reading is that it refuses more tersely, in words the regex does not list. I did not inspect those outputs, so that is a hypothesis.
- **7 cases and 3 runs is a small sample.** One case is worth 14 points, and the same model changed its result between runs.
- **What it does show:** the harness reports per-model pass rate, latency and token usage on identical inputs, which is the information needed to choose a cheaper model or to catch a regression when a provider updates one. Phrase-matching checks make results depend on style, which is the argument for the LLM-as-judge roadmap item.

To get the cost of your own runs, pass `--price-in` / `--price-out` (USD per 1M tokens) with the provider's current prices. The OpenAI adapter was exercised live on the example dataset (`gpt-5.4-mini`: 7/7 cases, no errors). That run found a real bug: the adapter sent `max_tokens`, which newer OpenAI models reject with a 400. It now sends `max_completion_tokens`, pinned by a test. Only one OpenAI model has been tried. The rest (runner, checks, report, gate, CLI) is covered by tests using the fake model.

## Design decisions

- **Deterministic checks first.** They are cheap, reproducible and explain *why* a case failed. LLM-as-judge is on the roadmap, but it should sit on top of a solid deterministic base.
- **Retries and timeouts live in the runner, not in the adapters**, so every provider behaves the same way and failures are reported per case.
- **Errors are results, not exceptions.** A timeout or API error becomes a failed case with the error message, so one bad call does not hide the rest of the report.
- **The gate looks at pass rate *and* new failures**, because a stable average can hide one case that broke while another got fixed.

## Roadmap

- [ ] LLM-as-judge check with a rubric and its own calibration set
- [ ] Retrieval metrics (hit@k, MRR) in the harness itself. Built and measured first in [rag-with-evals](https://github.com/Khimea/rag-with-evals)
- [ ] Tool-call assertions in the harness itself. Built first as behaviour checks in [agent-with-tests](https://github.com/Khimea/agent-with-tests)
- [ ] Tracing export in the harness itself. Done in agent-with-tests and checked against a local Phoenix
- [ ] HTML report

## Project layout

```text
llm_eval/   checks.py  runner.py  models.py  report.py  gate.py  cli.py
tests/      17 tests (checks, async runner, report, gate, CLI end to end)
examples/   dataset and fake-model answers (good and regressed)
assets/     banner and diagrams used by this README
```

## License

MIT, see [LICENSE](LICENSE).
