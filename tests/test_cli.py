"""Тесты CLI stylecheck."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from stylecheck.cli import main


def _run_cli(args: list[str]) -> int:
    """Запускает CLI в текущем процессе и возвращает exit code."""
    return main(args)


def test_cli_version(capsys: pytest.CaptureFixture[str]):
    """--version печатает версию и завершается с кодом 0."""
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "stylecheck" in captured.out
    assert "0.1.0" in captured.out


def test_cli_check_clean_file_exit_zero(tmp_path: Path, capsys):
    """На чистом файле CLI завершается с кодом 0."""
    py = tmp_path / "clean.py"
    py.write_text("x = 1\n", encoding="utf-8")
    ec = tmp_path / ".editorconfig"
    ec.write_text(
        "root = true\n\n[*]\nindent_style = space\nindent_size = 4\n",
        encoding="utf-8",
    )
    exit_code = _run_cli(["--root", str(tmp_path), "check", str(py)])
    assert exit_code == 0


def test_cli_check_bad_file_exit_one(tmp_path: Path, capsys):
    """На файле с нарушениями CLI завершается с кодом 1."""
    py = tmp_path / "bad.py"
    py.write_text("from os import *\n", encoding="utf-8")
    ec = tmp_path / ".editorconfig"
    ec.write_text("root = true\n\n[*]\n", encoding="utf-8")
    exit_code = _run_cli(["--root", str(tmp_path), "check", str(py)])
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "PY003" in captured.out


def test_cli_json_reporter(tmp_path: Path, capsys):
    """JSON-репортёр возвращает валидный JSON."""
    py = tmp_path / "bad.py"
    py.write_text("from os import *\n", encoding="utf-8")
    ec = tmp_path / ".editorconfig"
    ec.write_text("root = true\n\n[*]\n", encoding="utf-8")
    exit_code = _run_cli([
        "--root", str(tmp_path),
        "--reporter", "json",
        "check", str(py),
    ])
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["summary"]["errors"] >= 1
    assert payload["summary"]["exit_code"] == 1


def test_cli_html_reporter_to_file(tmp_path: Path, capsys):
    """HTML-репортёр пишет в файл, если указан --output."""
    py = tmp_path / "bad.py"
    py.write_text("from os import *\n", encoding="utf-8")
    ec = tmp_path / ".editorconfig"
    ec.write_text("root = true\n\n[*]\n", encoding="utf-8")
    out_html = tmp_path / "report.html"
    exit_code = _run_cli([
        "--root", str(tmp_path),
        "--reporter", "html",
        "--output", str(out_html),
        "check", str(py),
    ])
    assert exit_code == 1
    assert out_html.exists()
    content = out_html.read_text(encoding="utf-8")
    assert content.startswith("<!DOCTYPE html>")
    assert "PY003" in content


def test_cli_fix_rewrites_file(tmp_path: Path, capsys):
    """--fix перезаписывает файл с автоисправлениями."""
    py = tmp_path / "fix.py"
    py.write_text("x = 1   \n", encoding="utf-8")  # trailing whitespace
    ec = tmp_path / ".editorconfig"
    ec.write_text(
        "root = true\n\n[*]\ntrim_trailing_whitespace = true\n",
        encoding="utf-8",
    )
    exit_code = _run_cli([
        "--root", str(tmp_path),
        "--fix",
        "check", str(py),
    ])
    # После fix trailing whitespace убран, но повторный прогон чистый
    new_content = py.read_text(encoding="utf-8")
    assert "x = 1   \n" not in new_content
    assert "x = 1\n" in new_content


def test_cli_unknown_reporter_falls_back(tmp_path: Path):
    """Неизвестный репортёр отсекается argparse — запуск падает с SystemExit."""
    py = tmp_path / "x.py"
    py.write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        _run_cli([
            "--root", str(tmp_path),
            "--reporter", "yaml",  # не существует
            "check", str(py),
        ])


def test_cli_subprocess_exit_code(tmp_path: Path):
    """CLI запускается как отдельный процесс и возвращает корректный exit."""
    py = tmp_path / "bad.py"
    py.write_text("from os import *\n", encoding="utf-8")
    ec = tmp_path / ".editorconfig"
    ec.write_text("root = true\n\n[*]\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "stylecheck.cli",
         "--root", str(tmp_path),
         "check", str(py)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "PY003" in result.stdout
