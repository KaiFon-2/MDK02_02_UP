"""Загрузка и представление конфигурации модуля.

Конфигурация собирается из двух источников:

1. ``.editorconfig`` — кросс-языковые правила (отступы, конец строки,
   финальный перевод строки, наличие trailing whitespace).
2. ``pyproject.toml`` (секция ``[tool.stylecheck]``) — параметры модуля:
   какие расширения проверять, какие репортёры использовать по умолчанию,
   включать ли автоисправление, игнорировать ли пути.

Если файлы отсутствуют, используется разумный набор значений по умолчанию,
чтобы модуль работал «из коробки» на новом проекте.
"""

from __future__ import annotations

import configparser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


# ------------------- Значения по умолчанию -------------------

DEFAULT_INCLUDES = {
    ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    ".json", ".css", ".scss", ".html", ".md", ".yaml", ".yml",
}
DEFAULT_EXCLUDES = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    ".tox", ".mypy_cache", ".pytest_cache", "build", "dist",
}
DEFAULT_REPORTER = "text"


# ------------------- Модель данных -------------------

@dataclass
class EditorConfigSection:
    """Одна секция ``.editorconfig`` (применяется к набору файлов)."""

    pattern: str
    indent_style: str = "space"        # "space" | "tab"
    indent_size: int = 4
    tab_width: int = 4
    end_of_line: str = "lf"            # "lf" | "crlf" | "cr"
    charset: str = "utf-8"
    insert_final_newline: bool = True
    trim_trailing_whitespace: bool = True
    max_line_length: int = 0           # 0 — не проверять


@dataclass
class Config:
    """Полная конфигурация запуска модуля."""

    root: Path
    editorconfig_sections: list[EditorConfigSection] = field(
        default_factory=list
    )
    includes: set[str] = field(
        default_factory=lambda: set(DEFAULT_INCLUDES)
    )
    excludes: set[str] = field(
        default_factory=lambda: set(DEFAULT_EXCLUDES)
    )
    default_reporter: str = DEFAULT_REPORTER
    fix: bool = False
    max_line_length: int = 100         # глобальный лимит, если в EC = 0

    # ---------------- Доступ к правилам для файла ----------------

    def section_for(self, path: Path) -> EditorConfigSection:
        """Возвращает секцию .editorconfig, подходящую под путь файла.

        Если ни одна секция не подходит, возвращается секция по умолчанию.
        Реализация матчинга упрощённая — поддерживает ``*`` в начале/конце
        паттерна и пустой паттерн (``*``), что покрывает типичные сценарии.
        """

        rel = path.as_posix()
        for section in self.editorconfig_sections:
            if _matches(section.pattern, rel):
                return section
        return EditorConfigSection(pattern="*")

    # ---------------- Загрузка из файлов ----------------

    @classmethod
    def load(cls, root: Path | str = ".") -> "Config":
        """Собирает конфигурацию из ``root/.editorconfig`` и ``pyproject.toml``.

        Несуществующие файлы молча пропускаются — конфиг всегда валиден.
        """

        root_path = Path(root).resolve()
        cfg = cls(root=root_path)

        ec_path = root_path / ".editorconfig"
        if ec_path.exists():
            cfg.editorconfig_sections = _parse_editorconfig(ec_path)

        pp_path = root_path / "pyproject.toml"
        if pp_path.exists():
            _apply_pyproject(cfg, pp_path)

        return cfg


# ----------------- Внутренние функции парсинга -----------------

def _parse_editorconfig(path: Path) -> list[EditorConfigSection]:
    """Парсит ``.editorconfig`` через ``configparser``.

    Файл имеет INI-подобный синтаксис, но значения булевых полей могут быть
    ``true/false`` в любом регистре — приводим к нижнему регистру. Строка
    ``root = true`` (без секции) игнорируется.
    """

    parser = configparser.ConfigParser()
    # editorconfig допускает заголовки вида [*.{py,js}]
    parser.optionxform = str  # сохранить регистр значений
    # Читаем файл и пропускаем строки без секции (root = true и т.п.)
    text = path.read_text(encoding="utf-8")
    cleaned_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        # Пропускаем пары key=value вне секций (например, "root = true")
        if (
            stripped
            and not stripped.startswith("[")
            and not stripped.startswith("#")
            and not stripped.startswith(";")
            and "=" in stripped
            and not cleaned_lines
        ):
            continue
        if (
            stripped
            and not stripped.startswith("[")
            and not stripped.startswith("#")
            and not stripped.startswith(";")
            and "=" in stripped
        ):
            # Проверяем, что предыдущая непустая строка — заголовок секции
            has_section = any(
                cl.strip().startswith("[") for cl in cleaned_lines if cl.strip()
            )
            if not has_section:
                continue
        cleaned_lines.append(line)
    parser.read_string("\n".join(cleaned_lines))

    sections: list[EditorConfigSection] = []
    for raw_section in parser.sections():
        section = EditorConfigSection(pattern=raw_section)
        items = dict(parser.items(raw_section))
        if "indent_style" in items:
            section.indent_style = items["indent_style"].strip().lower()
        if "indent_size" in items:
            try:
                section.indent_size = int(items["indent_size"])
            except ValueError:
                pass
        if "tab_width" in items:
            try:
                section.tab_width = int(items["tab_width"])
            except ValueError:
                pass
        if "end_of_line" in items:
            section.end_of_line = items["end_of_line"].strip().lower()
        if "charset" in items:
            section.charset = items["charset"].strip().lower()
        if "insert_final_newline" in items:
            section.insert_final_newline = _to_bool(
                items["insert_final_newline"]
            )
        if "trim_trailing_whitespace" in items:
            section.trim_trailing_whitespace = _to_bool(
                items["trim_trailing_whitespace"]
            )
        if "max_line_length" in items:
            try:
                section.max_line_length = int(items["max_line_length"])
            except ValueError:
                pass
        sections.append(section)
    return sections


def _to_bool(value: str) -> bool:
    return value.strip().lower() in {"true", "yes", "1", "on"}


def _matches(pattern: str, path: str) -> bool:
    """Упрощённый матчинг паттерна editorconfig против POSIX-пути.

    Поддерживаемые конструкции:
      * ``*``       — любая последовательность без ``/``
      * ``*.ext``   — расширение в конце имени файла
      * ``**``      — любая последовательность, включая ``/``
      * ``{a,b}``   — перечисление альтернатив
    Этого достаточно для типичных ``.editorconfig``-файлов.
    """

    if not pattern or pattern == "*":
        return True
    # Развернуть {a,b}
    if "{" in pattern and "}" in pattern:
        start = pattern.index("{")
        end = pattern.index("}")
        prefix = pattern[:start]
        suffix = pattern[end + 1:]
        alternatives = pattern[start + 1:end].split(",")
        return any(
            _matches(prefix + alt + suffix, path) for alt in alternatives
        )
    # ** — любой путь
    if pattern == "**":
        return True
    # *.ext → файл с этим расширением
    if pattern.startswith("*."):
        ext = pattern[1:]  # оставляем точку
        return path.endswith(ext) and "/" not in path.rsplit("/", 1)[-1]
    # *suffix
    if pattern.startswith("*") and "*" not in pattern[1:]:
        return path.endswith(pattern[1:])
    # prefix*
    if pattern.endswith("*") and "*" not in pattern[:-1]:
        return path.startswith(pattern[:-1])
    return path == pattern


def _apply_pyproject(cfg: Config, path: Path) -> None:
    """Читает секцию ``[tool.stylecheck]`` из ``pyproject.toml``.

    Используется ``tomllib`` (Python 3.11+) либо ``tomli`` при наличии.
    """

    try:
        import tomllib  # type: ignore[import-not-found]
    except ModuleNotFoundError:
        try:
            import tomli as tomllib  # type: ignore[import-not-found]
        except ModuleNotFoundError:
            return  # без tomllib конфиг из pyproject недоступен

    with path.open("rb") as fh:
        data = tomllib.load(fh)
    section = data.get("tool", {}).get("stylecheck", {})
    if not section:
        return

    if "includes" in section and isinstance(section["includes"], list):
        cfg.includes = set(section["includes"])
    if "excludes" in section and isinstance(section["excludes"], list):
        cfg.excludes = set(section["excludes"])
    if "default_reporter" in section:
        cfg.default_reporter = str(section["default_reporter"])
    if "fix" in section:
        cfg.fix = bool(section["fix"])
    if "max_line_length" in section:
        cfg.max_line_length = int(section["max_line_length"])


def load_config(root: Path | str = ".") -> Config:
    """Удобная обёртка над ``Config.load`` для импорта из пакета."""

    return Config.load(root)
