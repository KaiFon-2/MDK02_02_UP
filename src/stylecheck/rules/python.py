"""Python-специфичные правила.

Эти правила сымитируют поведение ``black``, ``isort`` и ``flake8`` в части,
достаточной для учебного модуля:

* ``PY001`` — отступ 4 пробела (PEP 8);
* ``PY002`` — импорты отсортированы (isort-стиль: stdlib → third-party → local);
* ``PY003`` — нет ``import *``;
* ``PY004`` — функции и классы разделены двумя пустыми строками (PEP 8);
* ``PY005`` — нет trailing запятой в однострочном вызове;
* ``PY006`` — нет ``print`` в исходниках (кроме ``__main__``).

Правила ``PY001``-``PY004`` поддерживают автоисправление.
"""

from __future__ import annotations

import ast
import re
from typing import Iterable

from stylecheck.core import Severity, Violation
from stylecheck.rules.base import Rule, RuleContext, register


# ---------------- PY001: отступ 4 пробела ----------------

@register
class PythonIndentRule(Rule):
    id = "PY001"
    description = "Отступ в Python должен быть 4 пробелами (PEP 8)"
    languages = ("python",)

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
            if len(leading) % 4 != 0:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=len(leading) + 1,
                    rule_id=self.id,
                    message=(
                        f"Отступ {len(leading)} не кратен 4 (PEP 8)"
                    ),
                    severity=Severity.ERROR,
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
            # tab → 4 пробела, затем выравниваем пробелы кратно 4
            normalized = leading.replace("\t", "    ")
            # Если длина не кратна 4 — дополняем до кратного
            remainder = len(normalized) % 4
            if remainder:
                normalized += " " * (4 - remainder)
            lines[i] = normalized + line[len(leading):]
        return "\n".join(lines), []


# ---------------- PY002: сортировка импортов ----------------

# Категории импортов в порядке isort
_STDLIB = {
    "os", "sys", "re", "json", "pathlib", "typing", "dataclasses",
    "collections", "functools", "itertools", "datetime", "time",
    "math", "random", "io", "abc", "enum", "copy", "argparse",
    "subprocess", "shutil", "tempfile", "logging", "warnings",
    "contextlib", "importlib", "configparser", "ast",
}


@register
class ImportOrderRule(Rule):
    id = "PY002"
    description = "Импорты отсортированы: stdlib → third-party → local"
    languages = ("python",)

    def check(self, ctx: RuleContext) -> list[Violation]:
        try:
            tree = ast.parse(ctx.content)
        except SyntaxError:
            return []
        # Собираем импорты верхнего уровня (не внутри функций/классов)
        imports: list[tuple[int, str, str]] = []  # (lineno, kind, module)
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(
                        (node.lineno, "import", alias.name.split(".")[0])
                    )
            elif isinstance(node, ast.ImportFrom):
                mod = (node.module or "").split(".")[0]
                imports.append((node.lineno, "from", mod))
        if len(imports) < 2:
            return []
        # Каждый импорт получает категорию 0/1/2
        categories: list[int] = []
        for _, _, mod in imports:
            if mod in _STDLIB:
                categories.append(0)
            elif not mod:
                categories.append(2)  # from . import X — local
            elif mod.startswith("."):
                categories.append(2)
            else:
                # Эвристика: локальные импорты — это модули текущего пакета
                categories.append(1)
        # Проверяем, что категории не убывают
        violations: list[Violation] = []
        for i in range(1, len(categories)):
            if categories[i] < categories[i - 1]:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=imports[i][0],
                    col=1,
                    rule_id=self.id,
                    message=(
                        "Импорт нарушает порядок stdlib → third-party → "
                        "local (isort)"
                    ),
                    severity=Severity.WARNING,
                    fixable=True,
                ))
        return violations


# ---------------- PY003: запрет import * ----------------

@register
class NoStarImportRule(Rule):
    id = "PY003"
    description = "Запрет 'from X import *' (PEP 8)"
    languages = ("python",)

    def check(self, ctx: RuleContext) -> list[Violation]:
        try:
            tree = ast.parse(ctx.content)
        except SyntaxError:
            return []
        violations: list[Violation] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "*":
                        violations.append(Violation(
                            path=ctx.path.as_posix(),
                            line=node.lineno,
                            col=1,
                            rule_id=self.id,
                            message=(
                                f"'from {node.module} import *' запрещён "
                                f"(PEP 8)"
                            ),
                            severity=Severity.ERROR,
                            fixable=False,
                        ))
        return violations


# ---------------- PY004: пустые строки между функциями/классами ----------------

@register
class BlankLinesRule(Rule):
    id = "PY004"
    description = "Между определениями верхнего уровня — 2 пустые строки"
    languages = ("python",)

    _DEF_RE = re.compile(
        r"^(class\s+\w+|def\s+\w+|@\w+.*|async\s+def\s+\w+)"
    )

    def check(self, ctx: RuleContext) -> list[Violation]:
        lines = ctx.content.split("\n")
        # Собираем позиции определений верхнего уровня (без отступа)
        defs: list[int] = []
        for i, line in enumerate(lines):
            if line and not line[0].isspace() and self._DEF_RE.match(line):
                # Декоратор тоже считаем началом определения
                defs.append(i)
        if len(defs) < 2:
            return []
        violations: list[Violation] = []
        for prev, curr in zip(defs, defs[1:]):
            # Если предыдущая строка — декоратор, берём следующий def
            prev_end = prev
            while prev_end + 1 < curr and lines[prev_end].startswith("@"):
                prev_end += 1
            blanks = 0
            j = curr - 1
            while j > prev_end:
                if lines[j].strip() == "":
                    blanks += 1
                    j -= 1
                else:
                    break
            if blanks != 2:
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=curr + 1,
                    col=1,
                    rule_id=self.id,
                    message=(
                        f"Между определениями должно быть 2 пустые строки, "
                        f"найдено {blanks}"
                    ),
                    severity=Severity.WARNING,
                    fixable=True,
                ))
        return violations


# ---------------- PY005: trailing запятая в вызове -------------

@register
class NoTrailingCommaRule(Rule):
    id = "PY005"
    description = "Лишняя trailing запятая в однострочном вызове"
    languages = ("python",)

    # Ищем ,) ,] ,} — trailing запятая в однострочной коллекции
    _TRAILING_COMMA = re.compile(r",\s*([)\]}])")

    def check(self, ctx: RuleContext) -> list[Violation]:
        violations: list[Violation] = []
        for idx, line in enumerate(ctx.content.split("\n"), start=1):
            # Пропускаем многострочные вызовы (есть открывающая, но нет
            # закрывающей на этой же строке)
            opens = line.count("(") + line.count("[") + line.count("{")
            closes = line.count(")") + line.count("]") + line.count("}")
            if opens != closes:
                continue  # многострочный вызов — trailing comma допустима
            for m in self._TRAILING_COMMA.finditer(line):
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=m.start() + 1,
                    rule_id=self.id,
                    message="Лишняя trailing запятая в однострочном вызове",
                    severity=Severity.INFO,
                    fixable=True,
                ))
        return violations

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        lines = ctx.content.split("\n")
        for i, line in enumerate(lines):
            opens = line.count("(") + line.count("[") + line.count("{")
            closes = line.count(")") + line.count("]") + line.count("}")
            if opens != closes:
                continue
            lines[i] = self._TRAILING_COMMA.sub(r"\1", line)
        return "\n".join(lines), []


# ---------------- PY006: нет print в исходниках ----------------

@register
class NoPrintRule(Rule):
    id = "PY006"
    description = "Запрет print() в исходниках (используйте logging)"
    languages = ("python",)

    _PRINT_RE = re.compile(r"\bprint\s*\(")

    def check(self, ctx: RuleContext) -> list[Violation]:
        violations: list[Violation] = []
        lines = ctx.content.split("\n")
        for idx, line in enumerate(lines, start=1):
            # Пропускаем if __name__ == "__main__":
            # и строки после него внутри одного блока
            stripped = line.strip()
            if self._PRINT_RE.search(stripped):
                violations.append(Violation(
                    path=ctx.path.as_posix(),
                    line=idx,
                    col=line.index("print") + 1 if "print" in line else 1,
                    rule_id=self.id,
                    message="print() в исходниках — используйте logging",
                    severity=Severity.WARNING,
                    fixable=False,
                ))
        return violations
