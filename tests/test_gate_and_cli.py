import json
from pathlib import Path

from llm_eval.cli import main
from llm_eval.gate import compare
from llm_eval.report import summarize, to_markdown
from llm_eval.runner import CaseResult

EX = Path(__file__).parent.parent / "examples"


def results(*passed):
    return [CaseResult(f"c{i}", p, tags=["a"], latency_s=0.1 * (i + 1),
                       failed_checks=[] if p else ["x"]) for i, p in enumerate(passed)]


def test_summary_numbers_and_markdown():
    s = summarize(results(True, True, False, True), "m", price_in_per_mtok=1, price_out_per_mtok=2)
    assert s["total"] == 4 and s["passed"] == 3 and s["pass_rate"] == 0.75
    assert s["by_tag"] == {"a": 0.75} and s["failures"][0]["id"] == "c2"
    md = to_markdown(s)
    assert "75.0%" in md and "`c2`" in md


def test_gate_passes_when_equal_and_fails_on_drop_or_new_failure():
    base = summarize(results(True, True, True, False), "m")
    assert compare(summarize(results(True, True, True, False), "m"), base).ok
    drop = compare(summarize(results(True, False, False, False), "m"), base)
    assert not drop.ok and "drop" in drop.message
    swap = compare(summarize(results(True, True, False, True), "m"), base, max_drop=0.5)
    assert not swap.ok and "new failing" in swap.message


def test_cli_end_to_end_gate(tmp_path, capsys):
    good = tmp_path / "good.json"
    args = ["run", str(EX / "cases.jsonl")]
    assert main(args + ["--model", f"fake:{EX / 'answers_good.json'}", "--out", str(good)]) == 0
    assert json.loads(good.read_text())["pass_rate"] == 1.0
    code = main(args + ["--model", f"fake:{EX / 'answers_regressed.json'}", "--baseline", str(good)])
    assert code == 1
    assert "FAIL" in capsys.readouterr().out
