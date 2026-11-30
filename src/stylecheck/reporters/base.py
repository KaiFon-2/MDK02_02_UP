"""Базовый класс репортёра."""

from __future__ import annotations

from abc import ABC, abstractmethod

from stylecheck.core import Report


class Reporter(ABC):
    """Преобразует :class:`Report` в строку для вывода в консоль/файл/CI."""

    name: str = "base"

    @abstractmethod
    def format(self, report: Report) -> str:
        """Возвращает строковое представление отчёта."""
