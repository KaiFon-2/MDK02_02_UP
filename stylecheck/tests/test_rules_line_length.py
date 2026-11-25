"""Тесты правила SC001: максимальная длина строки."""

from stylecheck.rules import check_line_length, DEFAULT_MAX_LINE_LENGTH


def test_short_line_no_violation():
    """Короткая строка не должна давать нарушений."""
    lines = ["x = 1"]
    violations = list(check_line_length(lines))
    assert violations == []


def test_line_at_limit_no_violation():
    """Строка точно по лимиту не считается нарушением."""
    line = "x" * DEFAULT_MAX_LINE_LENGTH
    violations = list(check_line_length([line]))
    assert violations == []


def test_line_over_limit_emits_violation():
    """Строка длиннее лимита должна давать одно нарушение."""
    line = "x" * (DEFAULT_MAX_LINE_LENGTH + 5)
    violations = list(check_line_length([line]))
    assert len(violations) == 1
    v = violations[0]
    assert v.rule_id == "SC001"
    assert v.line == 1
    assert v.severity.value == "warning"


def test_multiple_long_lines():
    """Каждая длинная строка должна давать отдельное нарушение."""
    long = "y" * 120
    lines = ["short", long, "short", long]
    violations = list(check_line_length(lines))
    assert len(violations) == 2
    assert {v.line for v in violations} == {2, 4}


def test_custom_max_length():
    """Пользовательский порог должен учитываться."""
    line = "x" * 50
    assert list(check_line_length([line], max_length=40)) != []
    assert list(check_line_length([line], max_length=60)) == []
