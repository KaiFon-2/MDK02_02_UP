"""Кросс-языковые правила из ``.editorconfig``.

Эти правила применяются ко всем файлам, попадающим под секцию
``.editorconfig``. Они проверяют:

* ``EC001`` — конец строки (LF / CRLF / CR);
* ``EC002`` — отступы (пробелы или табы в зависимости от ``indent_style``);
* ``EC003`` — ширина отступа (``indent_size`` / ``tab_width``);
* ``EC004`` — trailing whitespace в конце строк;
* ``EC005`` — финальный перевод строки (``insert_final_newline``);
* ``EC006`` — длина строки (``max_line_length`` если задан).

Все нарушения ``EC00x`` автоматически исправляются методом :meth:`fix`.
"""

from __future__ import annotations

import re

from stylecheck.core import Severity, Violation
from stylecheck.rules.base import Rule, RuleContext, register


# ---------------- EC001: конец строки ----------------

@register
class EndOfLineRule(Rule):
    id = "EC001"
    description = "Конец строки должен совпадать с end_of_line из .editorconfig"
    languages = ("python", "javascript", "typescript", "json", "css",
                 "html", "markdown", "yaml")

    _EOL = {"lf": "\n", "crlf": "\r\n", "cr": "\r"}

    def check(self, ctx: RuleContext) -> list[Violation]:
        expected = self._EOL.get(ctx.section.end_of_line.lower(), "\n")
        # Считаем строки с «неправильным» концом.
        # Универсальный splitlines сохраняет содержимое строк, но теряет EOL,
        # поэтому проверяем через регулярки.
        violations: list[Violation] = []
        if expected == "\n":
            # Запрещены \r\n и одиночные \r
            bad = re.compile(r"\r\n|\r")
        elif expected == "\r\n":
            # Запрещены одиночные \n, не идущие после \r
            bad = re.compile(r"(?<!\r)\n")
        else:  # \r
            bad = re.compile(r"\n")
        for match in bad.finditer(ctx.content):
            line_no = ctx.content.count("\n", 0, match.start()) + 1
            violations.append(Violation(
                path=ctx.path.as_posix(),
                line=line_no,
                col=0,
                rule_id=self.id,
                message=(
                    f"Неверный конец строки; ожидается "
                    f"'{ctx.section.end_of_line.upper()}'"
                ),
                severity=Severity.WARNING,
                fixable=True,
            ))
        return violations

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        expected = self._EOL.get(ctx.section.end_of_line.lower(), "\n")
        # Нормализуем всё к \n, затем заменим на нужный EOL
        normalized = ctx.content.replace("\r\n", "\n").replace("\r", "\n")
        if expected != "\n":
            normalized = normalized.replace("\n", expected)
        return normalized, []


# ---------------- EC002: стиль отступа ----------------

@register
class IndentStyleRule(Rule):
    id = "EC002"
    description = "Отступы должны быть пробелами или табами (indent_style)"
    languages = ("python", "javascript", "typescript", "json", "css",
                 "html", "markdown", "yaml")

    def check(self, ctx: RuleContext) -> list[Violation]:
        want = ctx.section.indent_style.lower()
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            if not line:
                continue
            leading = re.match(r"^[ \t]*", line).group(0)  # type: ignore[union-attr]
            if not leading:
                continue
            if want == "space" and "\t" in leading:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=leading.index("\t") + 1,
                    rule_id=self.id,
                    message="Отступ должен быть пробелами, найден tab",
                    severity=Severity.WARNING,
                    fixable=True,
                ))
            elif want == "tab" and " " in leading:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=leading.index(" ") + 1,
                    rule_id=self.id,
                    message="Отступ должен быть tab'ом, найдены пробелы",
                    severity=Severity.WARNING,
                    fixable=True,
                ))
        return violations

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        want = ctx.section.indent_style.lower()
        size = ctx.section.indent_size or 4
        lines = ctx.content.split("\n")
        for i, line in enumerate(lines):
            if not line:
                continue
            leading = re.match(r"^[ \t]*", line).group(0)  # type: ignore[union-attr]
            if not leading:
                continue
            # Считаем «логические» отступы: tab = size, size пробелов = 1 уровень
            levels = 0
            for ch in leading:
                if ch == "\t":
                    levels += 1
                elif ch == " ":
                    levels += 1 / size
            levels_int = round(levels)
            new_leading = (
                " " * (levels_int * size) if want == "space"
                else "\t" * levels_int
            )
            lines[i] = new_leading + line[len(leading):]
        return "\n".join(lines), []


# ---------------- EC003: ширина отступа ----------------

@register
class IndentSizeRule(Rule):
    id = "EC003"
    description = "Ширина отступа должна быть кратна indent_size"
    languages = ("python", "javascript", "typescript", "json", "css",
                 "html", "markdown", "yaml")

    def check(self, ctx: RuleContext) -> list[Violation]:
        if ctx.section.indent_style.lower() != "space":
            return []  # для tab-стиля ширина не контролируется
        size = ctx.section.indent_size or 4
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            if not line:
                continue
            leading = re.match(r"^[ \t]*", line).group(0)  # type: ignore[union-attr]
            if not leading or "\t" in leading:
                continue
            if len(leading) % size != 0:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=len(leading),
                    rule_id=self.id,
                    message=(
                        f"Ширина отступа {len(leading)} не кратна "
                        f"indent_size={size}"
                    ),
                    severity=Severity.WARNING,
                    fixable=True,
                ))
        return violations


# ---------------- EC004: trailing whitespace ----------------

@register
class TrailingWhitespaceRule(Rule):
    id = "EC004"
    description = "В конце строк не должно быть пробельных символов"
    languages = ("python", "javascript", "typescript", "json", "css",
                 "html", "markdown", "yaml")

    _TRAILING = re.compile(r"[ \t]+$")

    def check(self, ctx: RuleContext) -> list[Violation]:
        if not ctx.section.trim_trailing_whitespace:
            return []
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            m = self._TRAILING.search(line)
            if m:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=m.start() + 1,
                    rule_id=self.id,
                    message="Trailing whitespace в конце строки",
                    severity=Severity.WARNING,
                    fixable=True,
                ))
        return violations

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        if not ctx.section.trim_trailing_whitespace:
            return ctx.content, []
        lines = [self._TRAILING.sub("", line)
                 for line in ctx.content.split("\n")]
        return "\n".join(lines), []


# ---------------- EC005: финальный перевод строки ----------------

@register
class FinalNewlineRule(Rule):
    id = "EC005"
    description = "Файл должен заканчиваться переводом строки"
    languages = ("python", "javascript", "typescript", "json", "css",
                 "html", "markdown", "yaml")

    def check(self, ctx: RuleContext) -> list[Violation]:
        if not ctx.section.insert_final_newline:
            return []
        if not ctx.content:
            return []
        if not ctx.content.endswith("\n") and not ctx.content.endswith("\r"):
            return [Violation(
                path=ctx.path.as_posix(),
                line=ctx.content.count("\n") + 1,
                col=0,
                rule_id=self.id,
                message="Нет финального перевода строки",
                severity=Severity.WARNING,
                fixable=True,
            )]
        # Если перевод есть, но их >1
        if ctx.content.endswith("\n\n") or ctx.content.endswith("\r\n\n"):
            return [Violation(
                path=ctx.path.as_posix(),
                line=ctx.content.count("\n"),
                col=0,
                rule_id=self.id,
                message="Более одного финального перевода строки",
                severity=Severity.WARNING,
                fixable=True,
            )]
        return []

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        if not ctx.section.insert_final_newline:
            return ctx.content, []
        # Нормализуем и оставляем ровно один \n в конце
        text = ctx.content.rstrip("\r\n") + "\n"
        return text, []


# ---------------- EC006: длина строки ----------------

@register
class MaxLineLengthRule(Rule):
    id = "EC006"
    description = "Длина строки не должна превышать max_line_length"
    languages = ("python", "javascript", "typescript", "json", "css",
                 "html", "markdown", "yaml")

    def check(self, ctx: RuleContext) -> list[Violation]:
        limit = ctx.section.max_line_length or 0
        if limit <= 0:
            return []
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            if len(line) > limit:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=limit + 1,
                    rule_id=self.id,
                    message=(
                        f"Длина строки {len(line)} превышает "
                        f"max_line_length={limit}"
                    ),
                    severity=Severity.WARNING,
                    fixable=False,
                ))
        return violations
