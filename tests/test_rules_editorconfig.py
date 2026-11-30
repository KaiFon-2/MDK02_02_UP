"""Тесты EditorConfig-правил (EC001-EC006)."""

from pathlib import Path

from stylecheck.config import EditorConfigSection
from stylecheck.core import Severity
from stylecheck.rules.base import RuleContext
from stylecheck.rules.editorconfig import (
    EndOfLineRule,
    FinalNewlineRule,
    IndentSizeRule,
    IndentStyleRule,
    MaxLineLengthRule,
    TrailingWhitespaceRule,
)


def _ctx(content: str, **kwargs) -> RuleContext:
    """Собирает RuleContext с настраиваемой секцией EC."""
    section = EditorConfigSection(pattern="*")
    for k, v in kwargs.items():
        setattr(section, k, v)
    return RuleContext(
        path=Path("test.py"),
        content=content,
        section=section,
        language="python",
    )


# ---------------- EC001: EndOfLine ----------------

def test_end_of_line_lf_detects_crlf():
    """CRLF-строки детектируются как нарушения при ожидаемом LF."""
    content = "first\r\nsecond\r\nthird\n"
    ctx = _ctx(content, end_of_line="lf")
    rule = EndOfLineRule()
    violations = rule.check(ctx)
    assert len(violations) == 2
    assert all(v.rule_id == "EC001" for v in violations)
    assert all(v.fixable for v in violations)


def test_end_of_line_fix_normalizes_to_lf():
    """Fix() приводит все EOL к LF."""
    content = "first\r\nsecond\rthird\n"
    ctx = _ctx(content, end_of_line="lf")
    rule = EndOfLineRule()
    new_content, remaining = rule.fix(ctx)
    assert new_content == "first\nsecond\nthird\n"
    assert remaining == []


# ---------------- EC002: IndentStyle ----------------

def test_indent_style_detects_tab_when_space_expected():
    """Таб-отступ детектируется при ожидаемом space."""
    content = "def foo():\n\treturn 1\n"
    ctx = _ctx(content, indent_style="space")
    rule = IndentStyleRule()
    violations = rule.check(ctx)
    assert len(violations) == 1
    assert violations[0].rule_id == "EC002"
    assert violations[0].line == 2
    assert violations[0].fixable is True


def test_indent_style_detects_space_when_tab_expected():
    """Пробельный отступ детектируется при ожидаемом tab."""
    content = "def foo():\n    return 1\n"
    ctx = _ctx(content, indent_style="tab")
    rule = IndentStyleRule()
    violations = rule.check(ctx)
    assert len(violations) == 1
    assert violations[0].rule_id == "EC002"


def test_indent_style_fix_converts_tab_to_spaces():
    """Fix() конвертирует tab'и в пробелы."""
    content = "def foo():\n\treturn 1\n"
    ctx = _ctx(content, indent_style="space", indent_size=4)
    rule = IndentStyleRule()
    new_content, _ = rule.fix(ctx)
    assert "\t" not in new_content
    assert "    return 1" in new_content


# ---------------- EC003: IndentSize ----------------

def test_indent_size_detects_non_multiple():
    """Отступ 3 пробела при indent_size=4 — нарушение."""
    content = "def foo():\n   return 1\n"
    ctx = _ctx(content, indent_style="space", indent_size=4)
    rule = IndentSizeRule()
    violations = rule.check(ctx)
    assert len(violations) == 1
    assert violations[0].rule_id == "EC003"


def test_indent_size_ignored_for_tab_style():
    """При indent_style=tab правило IndentSize не срабатывает."""
    content = "def foo():\n\t\treturn 1\n"
    ctx = _ctx(content, indent_style="tab", indent_size=4)
    rule = IndentSizeRule()
    assert rule.check(ctx) == []


# ---------------- EC004: TrailingWhitespace ----------------

def test_trailing_whitespace_detected():
    """Trailing whitespace в конце строк детектируется."""
    content = "first   \nsecond\t\nthird\n"
    ctx = _ctx(content, trim_trailing_whitespace=True)
    rule = TrailingWhitespaceRule()
    violations = rule.check(ctx)
    assert len(violations) == 2
    assert all(v.rule_id == "EC004" for v in violations)


def test_trailing_whitespace_fix_strips():
    """Fix() убирает trailing whitespace."""
    content = "first   \nsecond\t\nthird\n"
    ctx = _ctx(content, trim_trailing_whitespace=True)
    rule = TrailingWhitespaceRule()
    new_content, _ = rule.fix(ctx)
    assert new_content == "first\nsecond\nthird\n"


def test_trailing_whitespace_disabled_when_off():
    """Если trim_trailing_whitespace=False — правило не срабатывает."""
    content = "first   \n"
    ctx = _ctx(content, trim_trailing_whitespace=False)
    rule = TrailingWhitespaceRule()
    assert rule.check(ctx) == []


# ---------------- EC005: FinalNewline ----------------

def test_final_newline_missing():
    """Отсутствие финального перевода строки — нарушение."""
    content = "first\nsecond"
    ctx = _ctx(content, insert_final_newline=True)
    rule = FinalNewlineRule()
    violations = rule.check(ctx)
    assert len(violations) == 1
    assert violations[0].rule_id == "EC005"


def test_final_newline_fix_adds_one():
    """Fix() добавляет ровно один финальный перевод строки."""
    content = "first\nsecond"
    ctx = _ctx(content, insert_final_newline=True)
    rule = FinalNewlineRule()
    new_content, _ = rule.fix(ctx)
    assert new_content == "first\nsecond\n"


def test_final_newline_fix_strips_multiple():
    """Fix() убирает лишние финальные переводы строк."""
    content = "first\nsecond\n\n\n"
    ctx = _ctx(content, insert_final_newline=True)
    rule = FinalNewlineRule()
    new_content, _ = rule.fix(ctx)
    assert new_content == "first\nsecond\n"


# ---------------- EC006: MaxLineLength ----------------

def test_max_line_length_detects_long_lines():
    """Строки длиннее max_line_length — нарушение."""
    content = "short\n" + ("x" * 120) + "\n"
    ctx = _ctx(content, max_line_length=100)
    rule = MaxLineLengthRule()
    violations = rule.check(ctx)
    assert len(violations) == 1
    assert violations[0].line == 2
    assert violations[0].fixable is False


def test_max_line_length_zero_disables_rule():
    """max_line_length=0 отключает правило."""
    content = "x" * 500
    ctx = _ctx(content, max_line_length=0)
    rule = MaxLineLengthRule()
    assert rule.check(ctx) == []
