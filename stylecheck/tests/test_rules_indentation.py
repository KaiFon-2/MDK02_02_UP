"""Тесты правила SC002: отступы только пробелами, кратными 4."""

from stylecheck.rules import check_indentation


def test_no_indentation_no_violation():
    """Строки без отступов не дают нарушений."""
    lines = ["x = 1", "y = 2"]
    assert list(check_indentation(lines)) == []


def test_correct_4_space_indent_no_violation():
    """Отступ в 4 и 8 пробелов — корректный."""
    lines = ["def f():", "    x = 1", "    if x:", "        y = 2"]
    assert list(check_indentation(lines)) == []


def test_tab_indentation_violation():
    """Табуляция в отступе даёт ERROR."""
    lines = ["def f():", "\tx = 1"]
    violations = list(check_indentation(lines))
    assert len(violations) == 1
    assert violations[0].rule_id == "SC002"
    assert violations[0].severity.value == "error"


def test_non_multiple_of_four_violation():
    """Отступ в 3 пробела — нарушение (не кратно 4)."""
    lines = ["def f():", "   x = 1"]
    violations = list(check_indentation(lines))
    assert len(violations) == 1
    assert violations[0].rule_id == "SC002"
    assert violations[0].severity.value == "error"


def test_blank_lines_ignored():
    """Пустые строки не должны проверяться на отступ."""
    lines = ["def f():", "    x = 1", "", "    y = 2"]
    assert list(check_indentation(lines)) == []
