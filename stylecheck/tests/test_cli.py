"""Тесты точки входа CLI."""

from pathlib import Path

from stylecheck.__main__ import main


def test_cli_clean_file_exit_zero(tmp_path: Path, capsys):
    """CLI на чистом файле возвращает 0 и не печатает нарушений."""
    f = tmp_path / "ok.py"
    f.write_text("def foo():\n    return 1\n", encoding="utf-8")
    rc = main([str(f)])
    captured = capsys.readouterr()
    assert rc == 0
    assert "Ошибок: 0" in captured.out


def test_cli_bad_file_exit_one(tmp_path: Path, capsys):
    """CLI на файле с табами возвращает 1."""
    f = tmp_path / "bad.py"
    f.write_text("def foo():\n\tx = 1\n", encoding="utf-8")
    rc = main([str(f)])
    captured = capsys.readouterr()
    assert rc == 1
    assert "SC002" in captured.out


def test_cli_directory(tmp_path: Path, capsys):
    """CLI принимает директорию и находит .py внутри."""
    f = tmp_path / "mod.py"
    f.write_text("x = 1\n", encoding="utf-8")
    rc = main([str(tmp_path)])
    assert rc == 0
    captured = capsys.readouterr()
    assert "Проверено файлов: 1" in captured.out


def test_cli_custom_max_line_length(tmp_path: Path, capsys):
    """Флаг --max-line-length меняет порог."""
    f = tmp_path / "mod.py"
    f.write_text("x = '" + "a" * 50 + "'\n", encoding="utf-8")
    rc_default = main([str(f)])
    capsys.readouterr()
    rc_short = main([str(f), "--max-line-length", "40"])
    assert rc_default == 0
    assert rc_short == 0  # SC001 — warning, не error, код всё равно 0
    captured = capsys.readouterr()
    assert "SC001" in captured.out
