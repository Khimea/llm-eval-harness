"""llm-eval-harness: evaluate LLM outputs and gate regressions."""

from .checks import CheckResult, run_checks
from .gate import GateResult, compare
from .models import FakeModel, Model, ModelResponse, load_model
from .report import summarize, to_markdown
from .runner import Case, CaseResult, load_cases, run_cases

__all__ = [
    "Case", "CaseResult", "CheckResult", "FakeModel", "GateResult", "Model",
    "ModelResponse", "compare", "load_cases", "load_model", "run_cases",
    "run_checks", "summarize", "to_markdown",
]
