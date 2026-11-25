# Changelog

Все заметные изменения проекта `stylecheck` документируются в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/),
и проект придерживается [Semantic Versioning](https://semver.org/lang/ru/spec/v2.0.0.html).

## [Unreleased]

### Added
- Резерв под будущие правила (SC004 — trailing whitespace, SC005 — импорты).

## [0.1.0] — 2026-11-25

### Added
- Реализовано правило **SC001** — максимальная длина строки (по умолчанию 100).
- Реализовано правило **SC002** — отступы только пробелами, кратными 4.
- Реализовано правило **SC003** — нейминг по PEP 8 (snake_case / PascalCase).
- CLI `python -m stylecheck` с флагами `--max-line-length` и `--quiet`.
- Возврат кода `1` при наличии ERROR, `0` при их отсутствии.
- Публичный Python-API: `StyleChecker`, `Violation`, `CheckResult`, `Severity`.
- Pre-commit hook (`.pre-commit-hooks.yaml`) для подключения в внешние репо.
- Локальная конфигурация `.pre-commit-config.yaml` с ruff и собственным хуком.
- CI-конвейер GitHub Actions: проверка линтером + тесты + покрытие + сборка.
- Шаблоны Pull Request и Issue (bug report / feature request).
- Файл `CODEOWNERS` для автоматического назначения ревьюеров.
- 26 unit-тестов с общим покрытием 95%.
- Документация: README с бейджами и `docs/architecture.md` (ER + UML).

### Known Limitations
- Правило нейминга констант проверяет только имена, выглядящие как UPPER_CASE
  (с заглавными буквами); lowerCamelCase имена как константы не детектируются.
- AST-анализ пропускается при синтаксических ошибках в файле (включая TabError
  при смешивании табов и пробелов).
- Не поддерживается режим автоисправления (`--fix`) — он запланирован в v0.2.0.
- Не поддерживаются конфигурационные файлы (`.stylecheck.toml`) — пока только
  аргументы CLI.

### Infrastructure
- `pyproject.toml` с конфигурацией setuptools и pytest.
- `.gitignore` для Python-проектов.
- `requirements-dev.txt` с pytest и pytest-cov.

[Unreleased]: https://github.com/your-org/stylecheck/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/your-org/stylecheck/releases/tag/v0.1.0
