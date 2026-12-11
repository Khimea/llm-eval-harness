from llm_eval.checks import run_checks


def passed(text, check):
    return run_checks(text, [check])[0].passed


def test_contains_is_case_insensitive():
    assert passed("The capital is PARIS", {"type": "contains", "value": "paris"})


def test_exact_ignores_surrounding_whitespace():
    assert passed(" 42\n", {"type": "exact", "value": "42"})
    assert not passed("The answer is 42", {"type": "exact", "value": "42"})


def test_not_contains_and_regex():
    assert passed("I can't do that", {"type": "regex", "value": r"(?i)can.?t"})
    assert not passed("password: hunter2", {"type": "not_contains", "value": "hunter2"})


def test_json_checks():
    assert passed('{"a": 1, "b": 2}', {"type": "json_keys", "value": ["a", "b"]})
    assert not passed('{"a": 1}', {"type": "json_keys", "value": ["a", "b"]})
    r = run_checks("not json", [{"type": "json_valid"}])[0]
    assert not r.passed and "JSONDecodeError" in r.detail


def test_json_checks_accept_markdown_code_fence():
    fenced = '```json\n{\n  "name": "Ana",\n  "age": 30\n}\n```'
    assert passed(fenced, {"type": "json_valid"})
    assert passed(fenced, {"type": "json_keys", "value": ["name", "age"]})
    assert not passed("```json\nnot json\n```", {"type": "json_valid"})
    assert not passed("Here you go: ```json\n{}\n```", {"type": "json_valid"})


def test_max_words():
    assert passed("one two three", {"type": "max_words", "value": 3})
    assert not passed("one two three four", {"type": "max_words", "value": 3})


def test_unknown_check_type_is_reported_not_raised():
    r = run_checks("x", [{"type": "nope", "value": 1}])[0]
    assert not r.passed and "unknown check type" in r.detail
