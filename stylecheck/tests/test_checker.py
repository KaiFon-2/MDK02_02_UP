"""Тесты основного движка StyleChecker."""

from pathlib import Path

from stylecheck.checker import StyleChecker
from stylecheck.models import Severity


def test_checker_clean_file_no_violations(tmp_path: Path):
    """Чистый файл не должен давать нарушений."""
    src = (
        '"""Модуль."""\n\n\n'
        "def parse_data(input_data):\n"
        "    return input_data.strip()\n"
    )
    f = tmp_path / "good.py"
    f.write_text(src, encoding="utf-8")

    checker = StyleChecker()
    result = checker.check_file(f)
    assert result.violations == []
    assert result.has_errors is False


def test_checker_detects_all_three_rule_types(tmp_path: Path):
    """Файл с нарушениями всех трёх правил должен их все обнаружить.

    Внутри функции f используются только табы, чтобы Python корректно
    распарсил AST (смешивание табов и пробелов в одном блоке вызывает
    TabError, и правило нейминга не сможет выполниться).
    """
    src = (
        "class badName:\n"                          # SC003: класс в snake_case
        "    def BadMethod(self):\n"                 # SC003: метод в PascalCase
        "        return 1\n"
        "def f():\n"
        "\t\tx = '" + "a" * 120 + "'\n"             # SC002 + SC001
    )
    f = tmp_path / "bad.py"
    f.write_text(src, encoding="utf-8")

    checker = StyleChecker()
    result = checker.check_file(f)
    rule_ids = {v.rule_id for v in result.violations}
    assert {"SC001", "SC002", "SC003"}.issubset(rule_ids)
    assert result.has_errors is True


def test_checker_directory_recursion(tmp_path: Path):
    """Движок должен рекурсивно обходить директории."""
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.py").write_text("x = 2\n", encoding="utf-8")

    checker = StyleChecker()
    results = checker.check_paths([tmp_path])
    assert len(results) == 2
    paths = {r.file_path.name for r in results}
    assert paths == {"a.py", "b.py"}


def test_checker_unreadable_file(tmp_path: Path):
    """Нечитаемый файл должен дать одно нарушение SC000."""
    f = tmp_path / "ghost.py"
    # Файл не существует — check_file должен обработать OSError.
    checker = StyleChecker()
    result = checker.check_file(f)
    assert len(result.violations) == 1
    assert result.violations[0].rule_id == "SC000"
    assert result.violations[0].severity == Severity.ERROR


def test_format_results_summary():
    """format_results должен содержать итоговую строку со статистикой."""
    from stylecheck.checker import StyleChecker
    from stylecheck.models import CheckResult, Violation, Severity

    r = CheckResult(file_path=Path("x.py"))
    r.add(Violation("SC001", 1, 1, "long", Severity.WARNING))
    results = [r]
    text = StyleChecker.format_results(results)
    assert "Итого" in text or "Ошибок" in text
