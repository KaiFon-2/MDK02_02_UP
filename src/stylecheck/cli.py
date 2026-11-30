"""CLI-точка входа модуля stylecheck.

Поддерживает команды::

    stylecheck check [PATHS...]              # проверка стиля
    stylecheck fix   [PATHS...]              # автоисправление
    stylecheck --reporter=json check src/    # JSON-отчёт для CI
    stylecheck --reporter=html check src/ > report.html
    stylecheck --version

Возвращает код завершения 0, если ошибок нет, иначе 1 — удобно для CI.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from stylecheck import __version__
from stylecheck.reporters import get_reporter, available_reporters
from stylecheck.runner import run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stylecheck",
        description=(
            "Модуль автоматической проверки стиля кода и форматирования. "
            "Поддерживает Python и JavaScript/TypeScript, читает правила "
            "из .editorconfig и pyproject.toml."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"stylecheck {__version__}",
    )
    parser.add_argument(
        "--reporter", "-r",
        choices=available_reporters(),
        default="text",
        help="Формат вывода: text (по умолчанию), json, html",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Корень проекта (для поиска .editorconfig и pyproject.toml)",
    )
    parser.add_argument(
        "--fix", action="store_true",
        help="Применить автоисправление (перезаписывает файлы)",
    )
    parser.add_argument(
        "--output", "-o",
        default="-",
        help="Файл для вывода отчёта ('-' = stdout)",
    )
    parser.add_argument(
        "paths", nargs="+",
        help="Файлы или директории для проверки",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    report = run(
        paths=args.paths,
        root=args.root,
        fix=args.fix,
    )

    reporter = get_reporter(args.reporter)
    output = reporter.format(report)

    if args.output == "-":
        print(output)
    else:
        Path(args.output).write_text(output, encoding="utf-8")
        # В stderr — краткая сводка для CI-логов
        print(
            f"stylecheck: {len(report.violations)} violations "
            f"({report.error_count} errors, {report.warning_count} warnings) "
            f"in {len(report.files)} files. "
            f"Report saved to {args.output}",
            file=sys.stderr,
        )

    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
