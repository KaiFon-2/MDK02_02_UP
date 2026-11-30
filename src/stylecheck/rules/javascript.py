"""JavaScript/TypeScript-специфичные правила.

Эти правила сымитируют поведение ``prettier`` и базового ``eslint``:

* ``JS001`` — отступ 2 пробела (Prettier default);
* ``JS002`` — точка с запятой в конце оператора (semi: true);
* ``JS003`` — двойные кавычки → одинарные (Prettier default);
* ``JS004`` — trailing comma в многострочных вызовах (Prettier default);
* ``JS005`` — нет ``var`` (использовать ``let`` / ``const``);
* ``JS006`` — ``==`` / ``!=`` (использовать ``===`` / ``!==``).

Правила ``JS001``-``JS004`` поддерживают автоисправление. ``JS005``-``JS006``
помечены как ``fixable=False``, т.к. безопасный авто-переписывание требует
полноценного парсера JS (Babel / SWC).
"""

from __future__ import annotations

import re

from stylecheck.core import Severity, Violation
from stylecheck.rules.base import Rule, RuleContext, register


# ---------------- JS001: отступ 2 пробела ----------------

@register
class JsIndentRule(Rule):
    id = "JS001"
    description = "Отступ в JS/TS — 2 пробела (Prettier default)"
    languages = ("javascript", "typescript")

    _LEADING = re.compile(r"^[ \t]*")

    def check(self, ctx: RuleContext) -> list[Violation]:
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            if not line:
                continue
            leading = self._LEADING.match(line).group(0)  # type: ignore[union-attr]
            if "\t" in leading:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=leading.index("\t") + 1,
                    rule_id=self.id,
                    message="Отступ должен быть пробелами, найден tab",
                    severity=Severity.ERROR,
                    fixable=True,
                ))
                continue
            if len(leading) % 2 != 0:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=len(leading),
                    rule_id=self.id,
                    message=f"Отступ {len(leading)} не кратен 2 (Prettier)",
                    severity=Severity.WARNING,
                    fixable=True,
                ))
        return violations

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        lines = ctx.content.split("\n")
        for i, line in enumerate(lines):
            if not line:
                continue
            leading = self._LEADING.match(line).group(0)  # type: ignore[union-attr]
            if not leading:
                continue
            normalized = leading.replace("\t", "  ")
            remainder = len(normalized) % 2
            if remainder:
                normalized += " "
            lines[i] = normalized + line[len(leading):]
        return "\n".join(lines), []


# ---------------- JS002: точка с запятой ----------------

@register
class JsSemicolonRule(Rule):
    id = "JS002"
    description = "Точка с запятой в конце оператора (Prettier semi: true)"
    languages = ("javascript", "typescript")

    # Строки, которые НЕ должны заканчиваться точкой с запятой
    _SKIP_PREFIXES = (
        "if", "else", "for", "while", "do", "switch", "case", "default",
        "function", "class", "interface", "type", "enum", "try", "catch",
        "finally", "import", "export", "namespace", "declare", "abstract",
        "@", "//", "/*", "*", "*/",
    )
    _SKIP_SUFFIXES = ("{", "(", ",", "=>", "&&", "||", "+", "-", "?", ":",
                      "}")

    def check(self, ctx: RuleContext) -> list[Violation]:
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            stripped = line.rstrip()
            if not stripped:
                continue
            # Пропускаем строки, явно не заканчивающие оператор
            first_token = stripped.lstrip().split(" ", 1)[0]
            if any(stripped.lstrip().startswith(p) for p in self._SKIP_PREFIXES):
                continue
            if any(stripped.endswith(s) for s in self._SKIP_SUFFIXES):
                continue
            # Должна заканчиваться на ; или быть комментарием
            if not stripped.endswith(";") and not stripped.endswith("*/"):
                # Не пропускаем строки, заканчивающиеся на идентификатор/литерал
                last_char = stripped[-1]
                if last_char.isalnum() or last_char in ")]'\"":
                    violations.append(Violation(
                        path=ctx.path.as_posix(),
                        line=idx,
                        col=len(stripped) + 1,
                        rule_id=self.id,
                        message="Пропущена точка с запятой в конце оператора",
                        severity=Severity.WARNING,
                        fixable=True,
                    ))
        return violations

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        lines = ctx.content.split("\n")
        for i, line in enumerate(lines):
            stripped = line.rstrip()
            if not stripped:
                continue
            first_token = stripped.lstrip().split(" ", 1)[0]
            if any(stripped.lstrip().startswith(p) for p in self._SKIP_PREFIXES):
                continue
            if any(stripped.endswith(s) for s in self._SKIP_SUFFIXES):
                continue
            if stripped.endswith(";") or stripped.endswith("*/"):
                continue
            last_char = stripped[-1]
            if last_char.isalnum() or last_char in ")]'\"":
                # Добавляем ; с сохранением trailing whitespace
                lines[i] = stripped + ";" + line[len(stripped):]
        return "\n".join(lines), []


# ---------------- JS003: одинарные кавычки ----------------

@register
class JsQuoteRule(Rule):
    id = "JS003"
    description = "Одинарные кавычки для строк (Prettier singleQuote: true)"
    languages = ("javascript", "typescript")

    _DOUBLE_QUOTED = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"')

    def check(self, ctx: RuleContext) -> list[Violation]:
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            for m in self._DOUBLE_QUOTED.finditer(line):
                # Не трогаем двойные кавычки, в которых есть одинарные
                inner = m.group(1)
                if "'" in inner:
                    continue
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=m.start() + 1,
                    rule_id=self.id,
                    message="Двойные кавычки — переключите на одинарные",
                    severity=Severity.WARNING,
                    fixable=True,
                ))
        return violations

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        def _replace(m: re.Match) -> str:
            inner = m.group(1)
            if "'" in inner:
                return m.group(0)
            return "'" + inner + "'"
        new_content = self._DOUBLE_QUOTED.sub(_replace, ctx.content)
        return new_content, []


# ---------------- JS004: trailing comma в многострочных ------------

@register
class JsTrailingCommaRule(Rule):
    id = "JS004"
    description = "Trailing comma в многострочных коллекциях (Prettier)"
    languages = ("javascript", "typescript")

    def check(self, ctx: RuleContext) -> list[Violation]:
        # Эвристика: ищем строки, заканчивающиеся на ] или ) без запятой,
        # если предыдущая строка была частью многострочной коллекции
        violations: list[Violation] = []
        lines = ctx.content.split("\n")
        for idx in range(1, len(lines)):
            line = lines[idx]
            prev = lines[idx - 1].rstrip()
            stripped = line.strip()
            if not stripped or not prev:
                continue
            # Если текущая строка — закрывающая скобка, а предыдущая —
            # элемент без запятой
            if (stripped.startswith("]") or stripped.startswith(")")
                    or stripped.startswith("}")):
                if not prev.endswith(",") and not prev.endswith("{") \
                        and not prev.endswith("(") and not prev.endswith("["):
                    if prev and prev[-1] not in ";:":
                        violations.append(Violation(
                            path=ctx.path.as_posix(),
                            line=idx,
                            col=len(lines[idx - 1].rstrip()) + 1,
                            rule_id=self.id,
                            message="Пропущена trailing comma в многострочной коллекции",
                            severity=Severity.INFO,
                            fixable=True,
                        ))
        return violations


# ---------------- JS005: запрет var ----------------

@register
class NoVarRule(Rule):
    id = "JS005"
    description = "Запрет 'var' — используйте let / const (ES2015+)"
    languages = ("javascript", "typescript")

    _VAR_RE = re.compile(r"\bvar\s+\w+")

    def check(self, ctx: RuleContext) -> list[Violation]:
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            # Пропускаем комментарии
            stripped = line.strip()
            if stripped.startswith("//") or stripped.startswith("*"):
                continue
            for m in self._VAR_RE.finditer(line):
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=m.start() + 1,
                    rule_id=self.id,
                    message="'var' запрещён — используйте let / const",
                    severity=Severity.ERROR,
                    fixable=False,
                ))
        return violations


# ---------------- JS006: строгое равенство ----------------

@register
class StrictEqualityRule(Rule):
    id = "JS006"
    description = "Использовать === / !== вместо == / !="
    languages = ("javascript", "typescript")

    _EQ_RE = re.compile(r"(?<![=!<>])(={1,2})(?![=])")
    _NE_RE = re.compile(r"(?<![=!<>])(!{1,2})(?![=])")

    def check(self, ctx: RuleContext) -> list[Violation]:
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            # Ищем одиночное == или != (но не === или !==)
            for m in re.finditer(r"([^=<>!])==([^=])", line):
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=m.start() + 2,
                    rule_id=self.id,
                    message="Используйте === вместо ==",
                    severity=Severity.WARNING,
                    fixable=False,
                ))
            for m in re.finditer(r"([^=<>!])!=([^=])", line):
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=m.start() + 2,
                    rule_id=self.id,
                    message="Используйте !== вместо !=",
                    severity=Severity.WARNING,
                    fixable=False,
                ))
        return violations
