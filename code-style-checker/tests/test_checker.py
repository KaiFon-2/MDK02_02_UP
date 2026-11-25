"""Unit-тесты проверки стиля.

Позитивный: чистый код не даёт нарушений.
Негативный: неотсортированные импорты детектируются isort.
"""

from code_style_checker.checker import check


CLEAN_CODE = '''"""Модуль без нарушений стиля."""

import os
import sys


def main() -> int:
    """Точка входа."""
    return 0


if __name__ == "__main__":
    main()
'''

UNSORTED_IMPORTS = '''"""Модуль с неотсортированными импортами."""

import sys
import os


def main() -> None:
    print(os.getcwd(), sys.argv)
'''

SYNTAX_ERROR_CODE = "def broken(\n"


def test_clean_code_has_no_violations():
    """Позитивный: код без нарушений — пустой список."""
    result = check("clean.py", CLEAN_CODE)
    assert result.violations_count == 0
    assert result.violations == []


def test_unsorted_imports_are_detected():
    """Негативный: isort находит неотсортированные импорты (I001)."""
    result = check("imports.py", UNSORTED_IMPORTS)
    isort_codes = {v.code for v in result.violations if v.source == "isort"}
    assert "I001" in isort_codes


def test_syntax_error_blocks_further_checks():
    """Негативный: синтаксическая ошибка возвращает E0001 и блокирует Black/isort."""
    result = check("broken.py", SYNTAX_ERROR_CODE)
    assert result.violations_count >= 1
    ast_codes = {v.code for v in result.violations if v.source == "ast"}
    assert "E0001" in ast_codes
    # Black и isort не запускались
    sources = {v.source for v in result.violations}
    assert "black" not in sources
    assert "isort" not in sources
