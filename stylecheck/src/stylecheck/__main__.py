"""Точка входа CLI модуля stylecheck.

Запуск:
    python -m stylecheck path/to/file_or_dir [--max-line-length N]

Возвращает код 0, если ошибок (ERROR) нет, иначе 1.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Sequence

from stylecheck.checker import StyleChecker
from stylecheck.models import Severity


def build_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="stylecheck",
        description="Автоматическая проверка стиля Python-кода.",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="Файлы .py или директории для проверки.",
    )
    parser.add_argument(
        "--max-line-length",
        type=int,
        default=100,
        help="Максимальная длина строки (по умолчанию 100).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Выводить только нарушения, без итоговой статистики.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Главная функция CLI.

    Args:
        argv: Аргументы командной строки (по умолчанию берётся из sys.argv).

    Returns:
        0, если ошибок (ERROR) нет; 1, если есть хотя бы одна ошибка.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    checker = StyleChecker(max_line_length=args.max_line_length)
    results = checker.check_paths(args.paths)

    output_lines: List[str] = []
    total_errors = 0
    for r in results:
        for v in r.violations:
            output_lines.append(v.format(str(r.file_path)))
            if v.severity == Severity.ERROR:
                total_errors += 1

    if not args.quiet:
        total_warn = sum(r.warning_count for r in results)
        output_lines.append("")
        output_lines.append(
            f"Проверено файлов: {len(results)} | "
            f"Ошибок: {total_errors} | Предупреждений: {total_warn}"
        )

    if output_lines:
        print("\n".join(output_lines))

    return 1 if total_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
