"""Пакет stylecheck — модуль автоматической проверки стиля кода и форматирования.

Модуль проверяет Python-файлы по трём группам правил:
длина строк, отступы (только пробелы, кратность 4) и нейминг
(snake_case для функций/переменных, PascalCase для классов,
UPPER_CASE для констант).
"""

from stylecheck.models import Severity, Violation, CheckResult
from stylecheck.checker import StyleChecker

__version__ = "0.1.0"
__all__ = ["Severity", "Violation", "CheckResult", "StyleChecker", "__version__"]
