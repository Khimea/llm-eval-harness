"""Command line interface: llm-eval run <dataset.jsonl> --model <spec>."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from .gate import compare
from .models import load_model
from .report import summarize, to_markdown
from .runner import load_cases, run_cases


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="llm-eval", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run a dataset against a model")
    r.add_argument("dataset")
    r.add_argument("--model", default="fake", help="fake[:answers.json] | anthropic:<model> | openai:<model>")
    r.add_argument("--concurrency", type=int, default=5)
    r.add_argument("--timeout", type=float, default=30.0)
    r.add_argument("--retries", type=int, default=2)
    r.add_argument("--price-in", type=float, default=0.0, help="USD per 1M input tokens")
    r.add_argument("--price-out", type=float, default=0.0, help="USD per 1M output tokens")
    r.add_argument("--out", help="write JSON summary here")
    r.add_argument("--md", help="write Markdown report here")
    r.add_argument("--baseline", help="JSON summary to compare against (regression gate)")
    r.add_argument("--max-drop", type=float, default=0.02)
    a = p.parse_args(argv)

    cases = load_cases(a.dataset)
    model = load_model(a.model)
    results = asyncio.run(run_cases(cases, model, a.concurrency, a.timeout, a.retries))
    summary = summarize(results, model.name, a.price_in, a.price_out)

    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    md = to_markdown(summary)
    if a.md:
        Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.md).write_text(md, encoding="utf-8")
    print(md)

    if a.baseline:
        gate = compare(summary, json.loads(Path(a.baseline).read_text(encoding="utf-8")), a.max_drop)
        print(gate.message)
        return 0 if gate.ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
