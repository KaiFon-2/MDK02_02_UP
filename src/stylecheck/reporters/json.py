"""JSON-репортёр для CI-интеграций.

Возвращает JSON-объект с полями:

* ``summary`` — сводка по числу нарушений и файлов;
* ``violations`` — массив нарушений;
* ``files`` — массив отчётов по файлам.

Удобно парсить в GitHub Actions / GitLab CI для аннотаций к PR.
"""

from __future__ import annotations

import json

from stylecheck.core import Report
from stylecheck.reporters.base import Reporter


class JsonReporter(Reporter):
    name = "json"

    def format(self, report: Report) -> str:
        payload = {
            "summary": {
                "files_checked": len(report.files),
                "total_violations": len(report.violations),
                "errors": report.error_count,
                "warnings": report.warning_count,
                "info": report.info_count,
                "fixable": report.fixable_count,
                "fixed": report.fixed_count,
                "exit_code": report.exit_code,
            },
            "violations": [v.as_dict() for v in sorted(
                report.violations,
                key=lambda v: (v.path, v.line, v.col),
            )],
            "files": [
                {
                    "path": f.path,
                    "violations": len(f.violations),
                    "errors": sum(
                        1 for v in f.violations
                        if v.severity.value == "error"
                    ),
                    "fixed": f.fixed,
                }
                for f in report.files
            ],
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)
