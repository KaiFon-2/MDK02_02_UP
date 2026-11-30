"""Тесты загрузки и применения конфигурации."""

from pathlib import Path

from stylecheck.config import (
    Config,
    EditorConfigSection,
    _matches,
    _to_bool,
    DEFAULT_INCLUDES,
    DEFAULT_EXCLUDES,
)


def test_load_config_without_files_uses_defaults(tmp_path: Path):
    """Если .editorconfig и pyproject.toml отсутствуют — конфиг валиден."""
    cfg = Config.load(tmp_path)
    assert cfg.root == tmp_path.resolve()
    assert cfg.editorconfig_sections == []
    assert ".py" in cfg.includes
    assert ".js" in cfg.includes
    assert "node_modules" in cfg.excludes


def test_load_config_reads_editorconfig(tmp_path: Path):
    """Парсер .editorconfig корректно читает indent_style и indent_size."""
    ec = tmp_path / ".editorconfig"
    ec.write_text(
        "root = true\n\n"
        "[*.py]\n"
        "indent_style = space\n"
        "indent_size = 4\n"
        "max_line_length = 100\n\n"
        "[*.js]\n"
        "indent_style = space\n"
        "indent_size = 2\n",
        encoding="utf-8",
    )
    cfg = Config.load(tmp_path)
    assert len(cfg.editorconfig_sections) == 2
    py_section = cfg.section_for(Path("src/main.py"))
    assert py_section.indent_size == 4
    assert py_section.max_line_length == 100
    js_section = cfg.section_for(Path("src/main.js"))
    assert js_section.indent_size == 2


def test_section_for_falls_back_to_default(tmp_path: Path):
    """Если ни одна секция не подходит — возвращается секция '*' по умолчанию."""
    cfg = Config.load(tmp_path)
    section = cfg.section_for(Path("unknown.unknownext"))
    assert section.pattern == "*"
    assert section.indent_size == 4


def test_matches_pattern_braces():
    """Матчер поддерживает {py,js} перечисления."""
    assert _matches("*.{py,js}", "main.py")
    assert _matches("*.{py,js}", "main.js")
    assert not _matches("*.{py,js}", "main.ts")


def test_matches_pattern_double_star():
    """Матчер поддерживает ** для любого пути."""
    assert _matches("**", "src/deep/path/file.py")


def test_matches_pattern_extension():
    """Матчер поддерживает *.ext для расширений."""
    assert _matches("*.py", "main.py")
    assert _matches("*.py", "src/main.py")
    assert not _matches("*.py", "main.js")


def test_to_bool():
    assert _to_bool("true") is True
    assert _to_bool("True") is True
    assert _to_bool("yes") is True
    assert _to_bool("1") is True
    assert _to_bool("on") is True
    assert _to_bool("false") is False
    assert _to_bool("0") is False
    assert _to_bool("off") is False
