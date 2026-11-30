"""Тесты Python-правил (PY001-PY006)."""

from pathlib import Path

from stylecheck.config import EditorConfigSection
from stylecheck.core import Severity
from stylecheck.rules.base import RuleContext
from stylecheck.rules.python import (
    BlankLinesRule,
    ImportOrderRule,
    NoPrintRule,
    NoStarImportRule,
    NoTrailingCommaRule,
    PythonIndentRule,
)


def _ctx(content: str) -> RuleContext:
    section = EditorConfigSection(pattern="*")
    return RuleContext(
        path=Path("test.py"),
        content=content,
        section=section,
        language="python",
    )


# ---------------- PY001: отступ 4 пробела ----------------

def test_python_indent_detects_tab():
    """Таб-отступ в Python — ошибка (PY001)."""
    content = "def foo():\n\treturn 1\n"
    rule = PythonIndentRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "PY001"
    assert violations[0].severity == Severity.ERROR


def test_python_indent_detects_non_multiple_of_four():
    """Отступ 3 пробела в Python — ошибка (PY001)."""
    content = "def foo():\n   return 1\n"
    rule = PythonIndentRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert "4" in violations[0].message


def test_python_indent_fix_converts_tab_to_four_spaces():
    """Fix() заменяет tab на 4 пробела."""
    content = "def foo():\n\treturn 1\n"
    rule = PythonIndentRule()
    new_content, _ = rule.fix(_ctx(content))
    assert "\t" not in new_content
    assert "    return 1" in new_content


def test_python_indent_clean_code_passes(good_python: str):
    """Хороший Python-файл не даёт нарушений PY001."""
    rule = PythonIndentRule()
    assert rule.check(_ctx(good_python)) == []


# ---------------- PY002: сортировка импортов ----------------

def test_import_order_detects_wrong_order():
    """third-party перед stdlib — нарушение PY002."""
    content = (
        "import requests\n"
        "import os\n"
        "import sys\n"
    )
    rule = ImportOrderRule()
    violations = rule.check(_ctx(content))
    assert any(v.rule_id == "PY002" for v in violations)


def test_import_order_correct_passes():
    """Правильный порядок stdlib → third-party → local не даёт нарушений."""
    content = (
        "import os\n"
        "import sys\n"
        "import requests\n"
    )
    rule = ImportOrderRule()
    assert rule.check(_ctx(content)) == []


# ---------------- PY003: запрет import * ----------------

def test_no_star_import_detects():
    """from X import * — ошибка PY003."""
    content = "from os import *\n"
    rule = NoStarImportRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "PY003"
    assert violations[0].severity == Severity.ERROR


def test_no_star_import_clean_passes():
    """from os import path — без нарушений."""
    content = "from os import path\n"
    rule = NoStarImportRule()
    assert rule.check(_ctx(content)) == []


# ---------------- PY004: пустые строки между def ----------------

def test_blank_lines_detects_too_few():
    """Между def должны быть 2 пустые строки."""
    content = "def foo():\n    return 1\ndef bar():\n    return 2\n"
    rule = BlankLinesRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "PY004"


def test_blank_lines_correct_passes():
    """Правильные 2 пустые строки — без нарушений."""
    content = "def foo():\n    return 1\n\n\ndef bar():\n    return 2\n"
    rule = BlankLinesRule()
    assert rule.check(_ctx(content)) == []


# ---------------- PY005: trailing запятая ----------------

def test_no_trailing_comma_detects_single_line():
    """Лишняя запятая в foo(1, 2,) — нарушение PY005."""
    content = "x = foo(1, 2,)\n"
    rule = NoTrailingCommaRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "PY005"
    assert violations[0].severity == Severity.INFO


# ---------------- PY006: нет print ----------------

def test_no_print_detects():
    """print() в коде — нарушение PY006."""
    content = "def foo():\n    print('hello')\n"
    rule = NoPrintRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "PY006"
    assert violations[0].severity == Severity.WARNING


def test_no_print_clean_passes(good_python: str):
    """Хороший Python-файл без print — без нарушений PY006."""
    rule = NoPrintRule()
    assert rule.check(_ctx(good_python)) == []
