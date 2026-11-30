"""Базовые типы модуля: Severity, Violation, FileReport, Report.

Эти типы используются правилами, чекерами и репортёрами. Хранение результата
проверки в едином формате позволяет миксовать правила для разных языков и
выгружать violations одним списком в любой репортёр.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable


class Severity(str, Enum):
    """Уровень важности нарушения.

    Используется строковое значение, чтобы JSON-репортёр не ломался при
    сериализации enum-а.
    """

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"

    @property
    def weight(self) -> int:
        return {"info": 1, "warning": 2, "error": 3}[self.value]


@dataclass(frozen=True)
class Violation:
    """Одно нарушение правила в конкретном файле.

    Атрибуты:
        path: относительный путь к файлу.
        line: номер строки (1-индексация), ``0`` — файл целиком.
        col: номер колонки (1-индексация), ``0`` — без позиции.
        rule_id: идентификатор правила, например ``EC001`` или ``PY001``.
        message: человекочитаемое описание.
        severity: уровень важности.
        fixable: можно ли автоматически исправить.
    """

    path: str
    line: int
    col: int
    rule_id: str
    message: str
    severity: Severity = Severity.WARNING
    fixable: bool = False

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "line": self.line,
            "col": self.col,
            "rule_id": self.rule_id,
            "message": self.message,
            "severity": self.severity.value,
            "fixable": self.fixable,
        }


@dataclass
class FileReport:
    """Сводка по одному файлу: список violations + флаг изменения при fix."""

    path: str
    violations: list[Violation] = field(default_factory=list)
    fixed: bool = False

    @property
    def has_errors(self) -> bool:
        return any(v.severity == Severity.ERROR for v in self.violations)

    @property
    def fixable_count(self) -> int:
        return sum(1 for v in self.violations if v.fixable)


@dataclass
class Report:
    """Полный отчёт по всем проверенным файлам."""

    files: list[FileReport] = field(default_factory=list)

    @property
    def violations(self) -> list[Violation]:
        out: list[Violation] = []
        for f in self.files:
            out.extend(f.violations)
        return out

    @property
    def error_count(self) -> int:
        return sum(
            1 for v in self.violations if v.severity == Severity.ERROR
        )

    @property
    def warning_count(self) -> int:
        return sum(
            1 for v in self.violations if v.severity == Severity.WARNING
        )

    @property
    def info_count(self) -> int:
        return sum(
            1 for v in self.violations if v.severity == Severity.INFO
        )

    @property
    def fixable_count(self) -> int:
        return sum(1 for v in self.violations if v.fixable)

    @property
    def fixed_count(self) -> int:
        return sum(1 for f in self.files if f.fixed)

    @property
    def exit_code(self) -> int:
        """0 — нет ошибок, 1 — есть хотя бы одна ошибка."""

        return 1 if self.error_count > 0 else 0

    def add(self, file_report: FileReport) -> None:
        self.files.append(file_report)

    def extend(self, reports: Iterable[FileReport]) -> None:
        self.files.extend(reports)
