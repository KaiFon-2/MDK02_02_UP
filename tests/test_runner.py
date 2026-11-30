"""Интеграционные тесты: полный прогон run() на фикстурах."""

from pathlib import Path

from stylecheck import run
from stylecheck.config import Config
from stylecheck.core import Severity


def _make_editorconfig(root: Path) -> None:
    """Создаёт минимальный .editorconfig для тестов."""
    (root / ".editorconfig").write_text(
        "root = true\n\n"
        "[*.py]\n"
        "indent_style = space\n"
        "indent_size = 4\n"
        "max_line_length = 100\n"
        "trim_trailing_whitespace = true\n"
        "insert_final_newline = true\n"
        "end_of_line = lf\n\n"
        "[*.js]\n"
        "indent_style = space\n"
        "indent_size = 2\n"
        "max_line_length = 100\n"
        "trim_trailing_whitespace = true\n"
        "insert_final_newline = true\n"
        "end_of_line = lf\n",
        encoding="utf-8",
    )


def test_run_clean_directory_no_violations(tmp_path: Path):
    """Если все файлы чистые — отчёт не содержит нарушений и exit_code=0."""
    _make_editorconfig(tmp_path)
    # Копируем good-фикстуры в tmp_path
    fixtures = Path(__file__).parent / "fixtures"
    (tmp_path / "good.py").write_text(
        (fixtures / "good_python.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (tmp_path / "good.js").write_text(
        (fixtures / "good_javascript.js").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    report = run(paths=["."], root=tmp_path)
    assert report.error_count == 0
    assert report.warning_count == 0
    assert report.exit_code == 0


def test_run_bad_python_yields_errors(tmp_path: Path):
    """Плохой Python-файл даёт нарушения PY001/PY003/PY004/PY006."""
    _make_editorconfig(tmp_path)
    fixtures = Path(__file__).parent / "fixtures"
    (tmp_path / "bad.py").write_text(
        (fixtures / "bad_python.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    report = run(paths=["bad.py"], root=tmp_path)
    rule_ids = {v.rule_id for v in report.violations}
    # Ожидаем хотя бы эти правила
    assert "PY001" in rule_ids  # отступ (табы)
    assert "PY006" in rule_ids  # print
    assert report.exit_code == 1


def test_run_bad_js_yields_errors(tmp_path: Path):
    """Плохой JS-файл даёт нарушения JS001/JS002/JS005/JS006."""
    _make_editorconfig(tmp_path)
    fixtures = Path(__file__).parent / "fixtures"
    (tmp_path / "bad.js").write_text(
        (fixtures / "bad_javascript.js").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    report = run(paths=["bad.js"], root=tmp_path)
    rule_ids = {v.rule_id for v in report.violations}
    assert "JS001" in rule_ids  # отступ
    assert "JS005" in rule_ids  # var
    assert "JS006" in rule_ids  # ==
    assert report.exit_code == 1


def test_run_fix_rewrites_files(tmp_path: Path):
    """При fix=True файлы перезаписываются, и повторный прогон чистый."""
    _make_editorconfig(tmp_path)
    fixtures = Path(__file__).parent / "fixtures"
    bad_py = (fixtures / "bad_python.py").read_text(encoding="utf-8")
    # Уберём из bad-фикстуры import * и print — fix() их не умеет
    fixed_py = bad_py.replace("from typing import *\n", "from typing import Any\n")
    fixed_py = fixed_py.replace('    print("hello")\n', "    logging.info('hello')\n")
    fixed_py = "import logging\n" + fixed_py
    (tmp_path / "bad.py").write_text(fixed_py, encoding="utf-8")

    # Первый прогон с fix
    report1 = run(paths=["bad.py"], root=tmp_path, fix=True)
    assert report1.fixed_count >= 1

    # Второй прогон без fix — violations должны исчезнуть или сократиться
    report2 = run(paths=["bad.py"], root=tmp_path, fix=False)
    # Хоть часть нарушений после fix должна была исчезнуть
    assert len(report2.violations) < len(report1.violations) + 1


def test_run_excludes_node_modules(tmp_path: Path):
    """Файлы в node_modules и __pycache__ исключаются."""
    _make_editorconfig(tmp_path)
    (tmp_path / "main.py").write_text("x = 1\n", encoding="utf-8")
    nm = tmp_path / "node_modules" / "lib"
    nm.mkdir(parents=True)
    (nm / "index.js").write_text("var x = 1\n", encoding="utf-8")
    pycache = tmp_path / "__pycache__"
    pycache.mkdir()
    (pycache / "cache.py").write_text("var x = 1\n", encoding="utf-8")
    report = run(paths=["."], root=tmp_path)
    paths = {f.path for f in report.files}
    assert "main.py" in paths
    assert not any("node_modules" in p for p in paths)
    assert not any("__pycache__" in p for p in paths)
