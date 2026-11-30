"""stylecheck — настраиваемый модуль проверки стиля кода и форматирования.

Поддерживает несколько языков (Python, JavaScript/TypeScript), читает правила из
``.editorconfig`` и ``pyproject.toml``, умеет автоисправлять нарушения и
формирует отчёты в форматах text / json / html для локального запуска и CI.

Пример использования::

    from stylecheck import run

    report = run(paths=["src"], fix=False, reporter="text")
    print(report.format())
"""

from stylecheck.core import Severity, Violation, FileReport, Report
from stylecheck.config import Config, load_config
from stylecheck.runner import run

__version__ = "0.1.0"
__all__ = [
    "Severity",
    "Violation",
    "FileReport",
    "Report",
    "Config",
    "load_config",
    "run",
    "__version__",
]
