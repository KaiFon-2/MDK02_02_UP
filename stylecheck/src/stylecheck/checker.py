"""Основной движок проверки стиля кода.

StyleChecker объединяет все правила и применяется к файлам/директориям.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from stylecheck.models import CheckResult, Severity, Violation
from stylecheck import rules


class StyleChecker:
    """Движок проверки Python-файлов по набору правил.

    Attributes:
        max_line_length: Порог длины строки для правила SC001.
    """

    def __init__(self, max_line_length: int = rules.DEFAULT_MAX_LINE_LENGTH):
        self.max_line_length = max_line_length

    def check_source(self, source: str, file_path: Path) -> CheckResult:
        """Проверяет исходный текст модуля и возвращает результат.

        Args:
            source:    Текст Python-модуля.
            file_path: Путь к файлу (для отчёта).

        Returns:
            CheckResult со списком найденных нарушений.
        """
        result = CheckResult(file_path=file_path)
        lines = source.splitlines(keepends=False)
        for v in rules.check_line_length(lines, self.max_line_length):
            result.add(v)
        for v in rules.check_indentation(lines):
            result.add(v)
        for v in rules.check_naming(source):
            result.add(v)
        return result

    def check_file(self, path: Path) -> CheckResult:
        """Проверяет один .py файл.

        Args:
            path: Путь к Python-файлу.

        Returns:
            CheckResult. Если файл не читается — результат с одним ERROR.
        """
        try:
            source = path.read_text(encoding="utf-8")
        except OSError as exc:
            result = CheckResult(file_path=path)
            result.add(
                Violation(
                    rule_id="SC000",
                    line=0,
                    column=0,
                    message=f"Не удалось прочитать файл: {exc}",
                    severity=Severity.ERROR,
                )
            )
            return result
        return self.check_source(source, path)

    def check_paths(self, paths: Iterable[Path]) -> List[CheckResult]:
        """Проверяет набор файлов и/или директорий рекурсивно.

        Args:
            paths: Итерируемый объект с путями (файлы и/или директории).

        Returns:
            Список CheckResult, по одному на каждый найденный .py файл.
        """
        results: List[CheckResult] = []
        for p in paths:
            if p.is_dir():
                for py in sorted(p.rglob("*.py")):
                    results.append(self.check_file(py))
            elif p.suffix == ".py":
                results.append(self.check_file(p))
        return results

    @staticmethod
    def format_results(results: List[CheckResult]) -> str:
        """Форматирует список результатов в текстовый отчёт.

        Args:
            results: Список CheckResult.

        Returns:
            Многострочная строка с перечислением нарушений и итоговой
            статистикой.
        """
        lines: List[str] = []
        total_errors = 0
        total_warnings = 0
        for r in results:
            for v in r.violations:
                lines.append(v.format(str(r.file_path)))
                if v.severity == Severity.ERROR:
                    total_errors += 1
                elif v.severity == Severity.WARNING:
                    total_warnings += 1
        lines.append("")
        lines.append(
            f"Итого: {total_errors} ошибок, {total_warnings} предупреждений "
            f"в {len(results)} файлах."
        )
        return "\n".join(lines)
