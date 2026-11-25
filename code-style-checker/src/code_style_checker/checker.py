"""Сервис проверки стиля: Black + isort.

Возвращает структурированный список нарушений.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from black import InvalidInput, Mode, format_str
from isort import api as isort_api
from isort.settings import Config as IsortConfig

from code_style_checker.models import ViolationOut
from code_style_checker.parser import parse_source


@dataclass
class CheckResult:
    """Результат проверки файла."""

    file_path: str
    file_hash: str
    violations: List[ViolationOut] = field(default_factory=list)

    @property
    def violations_count(self) -> int:
        return len(self.violations)


def check(file_path: str, source: str, line_length: int = 88) -> CheckResult:
    """Проверить файл через Black и isort.

    Args:
        file_path: имя файла.
        source: текст исходного кода.
        line_length: максимальная длина строки.

    Returns:
        CheckResult с хешем и списком нарушений.
    """
    parsed = parse_source(file_path, source)
    result = CheckResult(file_path=file_path, file_hash=parsed.file_hash)

    # Сначала — синтаксические ошибки (блокируют дальнейшие проверки).
    if parsed.syntax_errors:
        for err in parsed.syntax_errors:
            line_no = int(err.split(":")[0].replace("line ", "") or 1)
            result.violations.append(
                ViolationOut(
                    line=line_no,
                    code="E0001",
                    message=f"Синтаксическая ошибка: {err}",
                    source="ast",
                )
            )
        return result

    # Black: форматирование.
    try:
        formatted = format_str(source, mode=Mode(line_length=line_length))
    except InvalidInput as exc:
        result.violations.append(
            ViolationOut(
                line=1, code="B000",
                message=f"Black: невозможно разобрать файл: {exc}",
                source="black",
            )
        )
    else:
        if formatted != source:
            result.violations.append(
                ViolationOut(
                    line=1, code="B001",
                    message="Black: требуется переформатирование",
                    source="black",
                )
            )

    # isort: сортировка импортов.
    config = IsortConfig(line_length=line_length, profile="black")
    try:
        sorted_src = isort_api.sort_code_string(source, config=config)
    except Exception as exc:
        result.violations.append(
            ViolationOut(
                line=1, code="I000",
                message=f"isort: ошибка сортировки: {exc}",
                source="isort",
            )
        )
    else:
        if sorted_src != source:
            result.violations.append(
                ViolationOut(
                    line=1, code="I001",
                    message="isort: импорты не отсортированы",
                    source="isort",
                )
            )

    return result
