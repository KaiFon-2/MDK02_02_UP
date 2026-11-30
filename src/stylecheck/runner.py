"""Исполнитель: обходит файлы, применяет правила, формирует отчёт.

Основная точка входа для программного использования::

    from stylecheck import run
    report = run(paths=["src"], fix=False)
    print(report.exit_code)
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from stylecheck.config import Config
from stylecheck.core import FileReport, Report
from stylecheck.rules import all_rules, rules_for_language
from stylecheck.rules.base import RuleContext


# ---------------- Определение языка файла ----------------

_EXT_TO_LANG = {
    ".py": "python", ".pyi": "python",
    ".js": "javascript", ".jsx": "javascript",
    ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
    ".json": "json",
    ".css": "css", ".scss": "css",
    ".html": "html",
    ".md": "markdown",
    ".yaml": "yaml", ".yml": "yaml",
}


def detect_language(path: Path) -> str | None:
    """Возвращает язык по расширению файла или ``None`` для неизвестных."""

    return _EXT_TO_LANG.get(path.suffix.lower())


# ---------------- Обход файлового дерева ----------------

def iter_files(
    root: Path,
    paths: Iterable[str | Path],
    config: Config,
) -> Iterable[Path]:
    """Обходит пути, возвращает файлы для проверки.

    Поддерживает как отдельные файлы, так и директории. Директории из
    ``Config.excludes`` пропускаются.
    """

    excludes = config.excludes
    includes = config.includes
    seen: set[Path] = set()
    for raw in paths:
        p = Path(raw)
        if not p.is_absolute():
            p = (root / p).resolve()
        if p.is_file():
            if p.suffix.lower() in includes and p not in seen:
                seen.add(p)
                yield p
            continue
        if not p.is_dir():
            continue
        for entry in p.rglob("*"):
            if not entry.is_file():
                continue
            # Проверяем excludes: если любая часть пути совпадает
            parts = set(entry.relative_to(root).parts)
            if parts & excludes:
                continue
            if entry.suffix.lower() not in includes:
                continue
            if entry in seen:
                continue
            seen.add(entry)
            yield entry


# ---------------- Основная функция run ----------------

def run(
    paths: Iterable[str | Path],
    *,
    root: Path | str = ".",
    fix: bool = False,
    reporter: str | None = None,
    config: Config | None = None,
) -> Report:
    """Запускает проверку стиля на ``paths``.

    Параметры:
        paths: список файлов или директорий для проверки.
        root: корень проекта (для поиска ``.editorconfig``).
        fix: если True — применять автоисправление и перезаписывать файлы.
        reporter: имя репортёра для логирования (не влияет на возврат).
        config: готовая конфигурация (иначе загружается из ``root``).

    Возвращает :class:`Report` со всеми violations.
    """

    config = config or Config.load(root)
    root_path = Path(root).resolve()
    fix = fix or config.fix
    report = Report()

    for path in iter_files(root_path, paths, config):
        language = detect_language(path)
        if language is None:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        section = config.section_for(path.relative_to(root_path))
        ctx = RuleContext(
            path=path.relative_to(root_path),
            content=content,
            section=section,
            language=language,
        )
        file_report = FileReport(path=ctx.path.as_posix())

        # Сначала EC-правила (для всех языков)
        # Затем язык-специфичные
        applicable: list = []
        from stylecheck.rules.editorconfig import (
            EndOfLineRule, IndentStyleRule, IndentSizeRule,
            TrailingWhitespaceRule, FinalNewlineRule, MaxLineLengthRule,
        )
        applicable.extend([
            EndOfLineRule(), IndentStyleRule(), IndentSizeRule(),
            TrailingWhitespaceRule(), FinalNewlineRule(), MaxLineLengthRule(),
        ])
        applicable.extend(rules_for_language(language))

        # Если fix=True — прогоняем fix() по цепочке, обновляя content
        if fix:
            new_content = content
            for rule in applicable:
                new_violations: list = []
                try:
                    new_content, new_violations = rule.fix(
                        RuleContext(
                            path=ctx.path,
                            content=new_content,
                            section=section,
                            language=language,
                        )
                    )
                except Exception:
                    # Если fix упал — оставляем исходный контент
                    continue
                # После fix violations от этого правила должны исчезнуть
            if new_content != content:
                path.write_text(new_content, encoding="utf-8")
                file_report.fixed = True
                content = new_content
                # Перечитываем контекст с исправленным контентом
                ctx = RuleContext(
                    path=ctx.path,
                    content=content,
                    section=section,
                    language=language,
                )

        # Финальная проверка — какие violations остались
        for rule in applicable:
            try:
                violations = rule.check(ctx)
            except Exception:
                continue
            file_report.violations.extend(violations)

        report.add(file_report)

    return report
