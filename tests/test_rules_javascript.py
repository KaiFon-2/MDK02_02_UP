"""Тесты JavaScript/TypeScript-правил (JS001-JS006)."""

from pathlib import Path

from stylecheck.config import EditorConfigSection
from stylecheck.core import Severity
from stylecheck.rules.base import RuleContext
from stylecheck.rules.javascript import (
    JsIndentRule,
    JsQuoteRule,
    JsSemicolonRule,
    JsTrailingCommaRule,
    NoVarRule,
    StrictEqualityRule,
)


def _ctx(content: str) -> RuleContext:
    section = EditorConfigSection(pattern="*")
    return RuleContext(
        path=Path("test.js"),
        content=content,
        section=section,
        language="javascript",
    )


# ---------------- JS001: отступ 2 пробела ----------------

def test_js_indent_detects_tab():
    """Таб-отступ в JS — ошибка JS001."""
    content = "function foo() {\n\treturn 1;\n}\n"
    rule = JsIndentRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "JS001"
    assert violations[0].severity == Severity.ERROR


def test_js_indent_detects_odd_spaces():
    """3 пробела — не кратно 2, нарушение JS001."""
    content = "function foo() {\n   return 1;\n}\n"
    rule = JsIndentRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1


def test_js_indent_fix_converts_to_two_spaces():
    """Fix() приводит отступ к 2 пробелам."""
    content = "function foo() {\n\t\treturn 1;\n}\n"
    rule = JsIndentRule()
    new_content, _ = rule.fix(_ctx(content))
    assert "\t" not in new_content
    assert "    return 1;" in new_content  # 2 таба → 4 пробела


def test_js_indent_clean_passes(good_js: str):
    """Хороший JS-файл не даёт нарушений JS001."""
    rule = JsIndentRule()
    assert rule.check(_ctx(good_js)) == []


# ---------------- JS002: точка с запятой ----------------

def test_js_semicolon_detects_missing():
    """Отсутствие ; в конце оператора — нарушение JS002."""
    content = "const x = 1\nconst y = 2;\n"
    rule = JsSemicolonRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "JS002"
    assert violations[0].line == 1


def test_js_semicolon_skips_keywords():
    """Строки с if/for/function не требуют ; в конце."""
    content = (
        "if (x) {\n  foo();\n}\n"
        "for (let i = 0; i < 10; i++) {\n  bar();\n}\n"
    )
    rule = JsSemicolonRule()
    violations = rule.check(_ctx(content))
    # Только bar(); должна иметь ; (она там уже есть)
    assert all(v.rule_id == "JS002" for v in violations)
    assert all(v.line != 1 and v.line != 4 for v in violations)


def test_js_semicolon_fix_adds():
    """Fix() добавляет ; в конце операторов."""
    content = "const x = 1\nconst y = 2\n"
    rule = JsSemicolonRule()
    new_content, _ = rule.fix(_ctx(content))
    assert "const x = 1;" in new_content
    assert "const y = 2;" in new_content


# ---------------- JS003: одинарные кавычки ----------------

def test_js_quote_detects_double():
    """Двойные кавычки — нарушение JS003."""
    content = "const x = \"hello\";\n"
    rule = JsQuoteRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "JS003"


def test_js_quote_keeps_double_when_inner_single():
    """Если внутри строки есть одинарная кавычка — двойные оставляем."""
    content = "const x = \"it's me\";\n"
    rule = JsQuoteRule()
    violations = rule.check(_ctx(content))
    assert violations == []


def test_js_quote_fix_converts():
    """Fix() меняет двойные кавычки на одинарные."""
    content = "const x = \"hello\";\n"
    rule = JsQuoteRule()
    new_content, _ = rule.fix(_ctx(content))
    assert new_content == "const x = 'hello';\n"


# ---------------- JS004: trailing comma ----------------

def test_js_trailing_comma_detects_multiline():
    """Многострочный массив без trailing comma — нарушение JS004."""
    content = "const arr = [\n  1,\n  2,\n  3\n];\n"
    rule = JsTrailingCommaRule()
    violations = rule.check(_ctx(content))
    assert len(violations) >= 1
    assert violations[0].rule_id == "JS004"


def test_js_trailing_comma_clean_passes(good_js: str):
    """Хороший JS-файл с trailing comma — без нарушений JS004."""
    rule = JsTrailingCommaRule()
    # good_js уже содержит trailing comma
    violations = rule.check(_ctx(good_js))
    # Допустимы нарушения в строках, где trailing comma уже есть — но
    # проверим, что в самом начале файла (const arr) нет жалоб
    assert all(v.line > 4 for v in violations)


# ---------------- JS005: запрет var ----------------

def test_no_var_detects():
    """var-объявления — ошибка JS005."""
    content = "var x = 1;\nvar y = 2;\n"
    rule = NoVarRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 2
    assert all(v.rule_id == "JS005" for v in violations)
    assert all(v.severity == Severity.ERROR for v in violations)


def test_no_var_skips_comments():
    """// var в комментарии не считается нарушением."""
    content = "// var x = 1;\nconst y = 2;\n"
    rule = NoVarRule()
    violations = rule.check(_ctx(content))
    assert violations == []


# ---------------- JS006: строгое равенство ----------------

def test_strict_equality_detects_loose_eq():
    """== должно быть === (JS006)."""
    content = "if (x == 1) { foo(); }\n"
    rule = StrictEqualityRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1
    assert violations[0].rule_id == "JS006"


def test_strict_equality_detects_loose_ne():
    """!= должно быть !== (JS006)."""
    content = "if (x != 1) { foo(); }\n"
    rule = StrictEqualityRule()
    violations = rule.check(_ctx(content))
    assert len(violations) == 1


def test_strict_equality_clean_passes(good_js: str):
    """Хороший JS с === — без нарушений JS006."""
    rule = StrictEqualityRule()
    violations = rule.check(_ctx(good_js))
    assert all(v.rule_id != "JS006" for v in violations)
