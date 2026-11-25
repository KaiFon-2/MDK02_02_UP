"""Модели данных модуля stylecheck.

Содержит классы для представления результатов проверки:
- Severity — уровень серьёзности нарушения.
- Violation — одно найденное нарушение стиля.
- CheckResult — совокупный результат проверки файла/файла.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List


class Severity(str, Enum):
    """Уровень серьёзности нарушения стиля кода."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"

    def __str__(self) -> str:  # pragma: no cover - тривиальный __str__
        return self.value


@dataclass(frozen=True)
class Violation:
    """Одно нарушение правила стиля в конкретной строке файла.

    Attributes:
        rule_id:     Идентификатор правила (например, SC001).
        line:        Номер строки (1-индексация), 0 — файл целиком.
        column:      Номер колонки (1-индексация), 0 — без указания.
        message:     Человекочитаемое описание нарушения.
        severity:    Уровень серьёзности (INFO/WARNING/ERROR).
        suggestion:  Опциональное предложение по исправлению.
    """

    rule_id: str
    line: int
    column: int
    message: str
    severity: Severity = Severity.WARNING
    suggestion: str | None = None

    def format(self, file_path: str) -> str:
        """Форматирует нарушение в строку вида path:line:col: message."""
        loc = f"{file_path}:{self.line}:{self.column}"
        return f"{loc}: [{self.rule_id}] {self.message}"


@dataclass
class CheckResult:
    """Результат проверки одного файла.

    Attributes:
        file_path:    Путь к проверенному файлу.
        violations:   Список найденных нарушений.
    """

    file_path: Path
    violations: List[Violation] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        """True, если есть хотя бы одно нарушение уровня ERROR."""
        return any(v.severity == Severity.ERROR for v in self.violations)

    @property
    def error_count(self) -> int:
        """Количество нарушений уровня ERROR."""
        return sum(1 for v in self.violations if v.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        """Количество нарушений уровня WARNING."""
        return sum(1 for v in self.violations if v.severity == Severity.WARNING)

    def add(self, violation: Violation) -> None:
        """Добавляет нарушение в результат."""
        self.violations.append(violation)
