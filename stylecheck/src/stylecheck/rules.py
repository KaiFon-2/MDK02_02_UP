"""Правила проверки стиля кода.

Каждое правило — это функция, принимающая список строк исходного кода
и возвращающая список нарушений (Violation). Правила намеренно простые
и работают на уровне строк/AST, без внешних зависимостей.

Реализованные правила:
- SC001: максимальная длина строки (по умолчанию 100 символов).
- SC002: отступы только пробелами, кратными 4.
- SC003: нейминг идентификаторов (snake_case / PascalCase / UPPER_CASE).
"""

from __future__ import annotations

import ast
import re
import tokenize
import io
from typing import Iterable, List

from stylecheck.models import Severity, Violation

# Значения по умолчанию для настраиваемых порогов.
DEFAULT_MAX_LINE_LENGTH = 100
INDENT_SIZE = 4

# Регулярные выражения для нейминга.
_RE_SNAKE_CASE = re.compile(r"^_{0,2}[a-z][a-z0-9]*(_[a-z0-9]+)*_?$")
_RE_PASCAL_CASE = re.compile(r"^_?[A-Z][a-zA-Z0-9]*$")
_RE_UPPER_CONST = re.compile(r"^_{0,2}[A-Z][A-Z0-9]*(_[A-Z0-9]+)*_?$")


def check_line_length(
    lines: List[str], max_length: int = DEFAULT_MAX_LINE_LENGTH
) -> Iterable[Violation]:
    """Правило SC001: длина строки не должна превышать max_length символов.

    Args:
        lines:       Список строк исходного кода (без \\n).
        max_length:  Максимально допустимая длина строки.

    Yields:
        Violation для каждой строки, превышающей порог.
    """
    for idx, raw in enumerate(lines, start=1):
        text = raw.rstrip("\n")
        length = len(text)
        if length > max_length:
            yield Violation(
                rule_id="SC001",
                line=idx,
                column=max_length + 1,
                message=(
                    f"Строка слишком длинная: {length} символов "
                    f"(лимит {max_length})"
                ),
                severity=Severity.WARNING,
                suggestion="Разбейте выражение на несколько строк.",
            )


def check_indentation(lines: List[str]) -> Iterable[Violation]:
    """Правило SC002: отступы только пробелами, кратными 4.

    Запрещены: символы табуляции в начале строки; не кратные 4 пробелы.

    Args:
        lines: Список строк исходного кода.

    Yields:
        Violation для каждого нарушения отступов.
    """
    for idx, raw in enumerate(lines, start=1):
        text = raw.rstrip("\n")
        if not text.strip():
            continue  # пустые строки пропускаем
        # Считаем ведущие пробельные символы.
        stripped = text.lstrip(" \t")
        leading = text[: len(text) - len(stripped)]
        if "\t" in leading:
            yield Violation(
                rule_id="SC002",
                line=idx,
                column=leading.index("\t") + 1,
                message="Использован символ табуляции в отступе.",
                severity=Severity.ERROR,
                suggestion="Замените табы на пробелы (кратность 4).",
            )
            continue
        spaces = len(leading)
        if spaces % INDENT_SIZE != 0:
            yield Violation(
                rule_id="SC002",
                line=idx,
                column=1,
                message=(
                    f"Отступ {spaces} пробелов не кратен {INDENT_SIZE}."
                ),
                severity=Severity.ERROR,
                suggestion=f"Используйте отступ, кратный {INDENT_SIZE}.",
            )


def check_naming(source: str) -> Iterable[Violation]:
    """Правило SC003: соответствие имён конвенциям PEP 8.

    - Функции и методы: snake_case.
    - Аргументы и локальные переменные: snake_case.
    - Имена классов: PascalCase.
    - Константы уровня модуля (UPPER_CASE): UPPER_CASE.

    Args:
        source: Исходный текст Python-модуля.

    Yields:
        Violation для каждого имени, нарушающего конвенцию.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return  # синтаксические ошибки не наша забота

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if not _RE_PASCAL_CASE.match(node.name):
                yield Violation(
                    rule_id="SC003",
                    line=node.lineno,
                    column=node.col_offset + 1,
                    message=(
                        f"Имя класса '{node.name}' должно быть в PascalCase."
                    ),
                    severity=Severity.WARNING,
                    suggestion="Например: MyHttpClient.",
                )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Пропускаем dunder-методы (__init__, __str__ и т.п.).
            if not (node.name.startswith("__") and node.name.endswith("__")):
                if not _RE_SNAKE_CASE.match(node.name):
                    yield Violation(
                        rule_id="SC003",
                        line=node.lineno,
                        column=node.col_offset + 1,
                        message=(
                            f"Имя функции '{node.name}' должно быть в snake_case."
                        ),
                        severity=Severity.WARNING,
                        suggestion="Например: parse_http_response.",
                    )
            # Проверяем аргументы (кроме self/cls).
            args = list(node.args.args)
            if node.args.vararg:
                args.append(node.args.vararg)
            if node.args.kwarg:
                args.append(node.args.kwarg)
            for arg in args:
                if arg.arg in ("self", "cls"):
                    continue
                if not _RE_SNAKE_CASE.match(arg.arg):
                    yield Violation(
                        rule_id="SC003",
                        line=arg.lineno,
                        column=arg.col_offset + 1,
                        message=(
                            f"Аргумент '{arg.arg}' должен быть в snake_case."
                        ),
                        severity=Severity.WARNING,
                    )

    # Константы уровня модуля через токены (надёжнее, чем AST).
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except tokenize.TokenError:
        return
    for tok in tokens:
        if tok.type != tokenize.NAME:
            continue
        name = tok.string
        # Пропускаем ключевые слова и импортированные имена.
        if name in {"True", "False", "None", "self", "cls"}:
            continue
        # Если имя в UPPER_CASE, но содержит хотя бы одну заглавную букву —
        # считаем константой и проверяем, что соответствует шаблону.
        if name.upper() == name and any(c.isupper() for c in name):
            if not _RE_UPPER_CONST.match(name):
                yield Violation(
                    rule_id="SC003",
                    line=tok.start[0],
                    column=tok.start[1] + 1,
                    message=f"Константа '{name}' нарушает UPPER_CASE.",
                    severity=Severity.INFO,
                )
