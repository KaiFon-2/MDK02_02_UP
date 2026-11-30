"""Текстовый репортёр для консольного вывода.

Формат близок к ``flake8``::

    src/stylecheck/cli.py:42:5: E501 line too long (110 > 100 characters)
    src/stylecheck/rules/python.py:18:1: PY003 'from os import *' запрещён

    Found 12 violations (3 errors, 7 warnings, 2 info) across 4 files.
    Fixable: 9 of 12.
"""

from __future__ import annotations

from stylecheck.core import Report, Severity
from stylecheck.reporters.base import Reporter


class TextReporter(Reporter):
    name = "text"

    def format(self, report: Report) -> str:
        if not report.violations and not report.files:
            return "No files checked."

        lines: list[str] = []
        # Сортировка по файлу → строке → колонке
        sorted_violations = sorted(
            report.violations,
            key=lambda v: (v.path, v.line, v.col),
        )
        for v in sorted_violations:
            pos = f"{v.path}:{v.line}:{v.col}"
            lines.append(
                f"{pos}: {v.rule_id} {v.message} "
                f"[{v.severity.value}{'fixable' if v.fixable else ''}]"
            )

        if report.fixed_count:
            lines.append("")
            lines.append(
                f"Auto-fixed {report.fixed_count} file(s); "
                f"remaining violations below."
            )

        lines.append("")
        lines.append(
            f"Found {len(report.violations)} violations "
            f"({report.error_count} errors, "
            f"{report.warning_count} warnings, "
            f"{report.info_count} info) "
            f"across {len(report.files)} file(s)."
        )
        if report.fixable_count:
            lines.append(
                f"Fixable: {report.fixable_count} of "
                f"{len(report.violations)}."
            )
        return "\n".join(lines)
