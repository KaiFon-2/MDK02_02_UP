"""Тесты репортёров (text / json / html)."""

import json

from stylecheck.core import FileReport, Report, Severity, Violation
from stylecheck.reporters import available_reporters, get_reporter
from stylecheck.reporters.html import HtmlReporter
from stylecheck.reporters.json import JsonReporter
from stylecheck.reporters.text import TextReporter


def _sample_report() -> Report:
    """Сборка отчёта с тремя нарушениями для тестов."""
    report = Report()
    report.add(FileReport(
        path="src/main.py",
        violations=[
            Violation(
                path="src/main.py", line=10, col=5,
                rule_id="PY001", message="Отступ должен быть пробелами",
                severity=Severity.ERROR, fixable=True,
            ),
            Violation(
                path="src/main.py", line=20, col=1,
                rule_id="PY006", message="print() в исходниках",
                severity=Severity.WARNING, fixable=False,
            ),
        ],
    ))
    report.add(FileReport(
        path="src/utils.js",
        violations=[
            Violation(
                path="src/utils.js", line=5, col=1,
                rule_id="JS005", message="'var' запрещён",
                severity=Severity.ERROR, fixable=False,
            ),
        ],
        fixed=True,
    ))
    return report


# ---------------- Реестр репортёров ----------------

def test_available_reporters_contains_text_json_html():
    """Все три встроенных репортёра зарегистрированы."""
    reporters = available_reporters()
    assert "text" in reporters
    assert "json" in reporters
    assert "html" in reporters


def test_get_reporter_returns_instance():
    """get_reporter возвращает экземпляр нужного класса."""
    assert isinstance(get_reporter("text"), TextReporter)
    assert isinstance(get_reporter("json"), JsonReporter)
    assert isinstance(get_reporter("html"), HtmlReporter)


def test_get_reporter_unknown_raises():
    """Неизвестное имя репортёра → ValueError."""
    try:
        get_reporter("yaml")
        assert False, "Ожидался ValueError"
    except ValueError:
        pass


# ---------------- TextReporter ----------------

def test_text_reporter_format_empty():
    """Пустой отчёт возвращает 'No files checked.'."""
    reporter = TextReporter()
    output = reporter.format(Report())
    assert output == "No files checked."


def test_text_reporter_lists_violations_sorted():
    """Violations выводятся отсортированными по пути/строке/колонке."""
    reporter = TextReporter()
    output = reporter.format(_sample_report())
    # По алфавиту: src/main.py (m) идёт раньше src/utils.js (u)
    assert "src/main.py" in output
    assert "src/utils.js" in output
    assert output.index("src/main.py") < output.index("src/utils.js")
    # Идентификаторы правил присутствуют
    assert "PY001" in output
    assert "JS005" in output
    # Сводка внизу
    assert "Found 3 violations" in output
    assert "2 errors" in output
    assert "1 warnings" in output
    assert "Fixable: 1 of 3" in output


# ---------------- JsonReporter ----------------

def test_json_reporter_returns_valid_json():
    """JSON-репортёр возвращает валидный JSON."""
    reporter = JsonReporter()
    output = reporter.format(_sample_report())
    payload = json.loads(output)
    assert "summary" in payload
    assert "violations" in payload
    assert "files" in payload


def test_json_reporter_summary_correct():
    """Сводка JSON содержит корректные счётчики."""
    reporter = JsonReporter()
    payload = json.loads(reporter.format(_sample_report()))
    s = payload["summary"]
    assert s["files_checked"] == 2
    assert s["total_violations"] == 3
    assert s["errors"] == 2
    assert s["warnings"] == 1
    assert s["info"] == 0
    assert s["fixable"] == 1
    assert s["fixed"] == 1
    assert s["exit_code"] == 1  # есть ошибки


# ---------------- HtmlReporter ----------------

def test_html_reporter_contains_doctype_and_title():
    """HTML-репортёр возвращает корректный HTML-документ."""
    reporter = HtmlReporter()
    output = reporter.format(_sample_report())
    assert output.startswith("<!DOCTYPE html>")
    assert "<title>stylecheck report</title>" in output
    assert "</html>" in output


def test_html_reporter_empty_report():
    """Пустой отчёт генерирует 'No violations' блок."""
    reporter = HtmlReporter()
    output = reporter.format(Report())
    assert "No violations found" in output


def test_html_reporter_escapes_html():
    """HTML-спецсимволы в сообщениях экранируются."""
    report = Report()
    report.add(FileReport(
        path="x.py",
        violations=[Violation(
            path="x.py", line=1, col=1, rule_id="X001",
            message="<script>alert('xss')</script>",
            severity=Severity.ERROR,
        )],
    ))
    reporter = HtmlReporter()
    output = reporter.format(report)
    assert "<script>alert" not in output
    assert "&lt;script&gt;" in output


# ---------------- Report.exit_code ----------------

def test_report_exit_code_zero_when_no_errors():
    """Если нет ошибок — exit_code = 0."""
    report = Report()
    report.add(FileReport(
        path="x.py",
        violations=[Violation(
            path="x.py", line=1, col=1, rule_id="X001",
            message="warning", severity=Severity.WARNING,
        )],
    ))
    assert report.exit_code == 0


def test_report_exit_code_one_when_errors():
    """Если есть хотя бы одна ошибка — exit_code = 1."""
    report = Report()
    report.add(FileReport(
        path="x.py",
        violations=[Violation(
            path="x.py", line=1, col=1, rule_id="X001",
            message="error", severity=Severity.ERROR,
        )],
    ))
    assert report.exit_code == 1
