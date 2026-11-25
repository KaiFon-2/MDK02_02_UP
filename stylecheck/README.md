# stylecheck — модуль автоматической проверки стиля кода

[![CI](https://github.com/your-org/stylecheck/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/stylecheck/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/coverage-95%25-brightgreen)](https://github.com/your-org/stylecheck/actions)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![Version](https://img.shields.io/badge/version-0.1.0-blue)](CHANGELOG.md)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Code Style](https://img.shields.io/badge/code%20style-PEP%208-orange)](https://peps.python.org/pep-0008/)

`stylecheck` — простой и быстрый линтер для Python-кода, проверяющий три
группы правил PEP 8: максимальную длину строк, корректность отступов
(только пробелы, кратность 4) и нейминг идентификаторов (snake_case /
PascalCase / UPPER_CASE). Модуль реализован на чистом Python без внешних
зависимостей и подходит для запуска локально, в pre-commit hooks и в
CI-конвейере.

---

## Содержание

- [Возможности](#возможности)
- [Архитектура](#архитектура)
- [Быстрый старт](#быстрый-старт)
- [Установка](#установка)
- [Использование CLI](#использование-cli)
- [Использование как библиотека](#использование-как-библиотека)
- [Pre-commit hook](#pre-commit-hook)
- [CI/CD](#cicd)
- [Тестирование](#тестирование)
- [Правила](#правила)
- [Структура проекта](#структура-проекта)
- [Развитие проекта](#развитие-проекта)
- [Лицензия](#лицензия)

---

## Возможности

- **SC001 — Длина строк**: строки длиннее лимита (по умолчанию 100
  символов) помечаются как WARNING.
- **SC002 — Отступы**: табы в отступах и отступы не кратные 4
  помечаются как ERROR.
- **SC003 — Нейминг**: имена классов в PascalCase, функции/переменные в
  snake_case; нарушение помечается как WARNING.
- **CLI** с понятным выводом `path:line:col: [RULE] message`.
- **Код возврата**: `0` если ошибок нет, `1` если есть хотя бы один ERROR.
- **Pre-commit hook** из коробки (`.pre-commit-hooks.yaml`).
- **CI-конвейер** на GitHub Actions (см. `.github/workflows/ci.yml`).
- **95% покрытие кода** unit-тестами.

## Архитектура

Подробное описание архитектуры, ER-диаграммы и UML — в
[`docs/architecture.md`](docs/architecture.md). Краткая схема:

```
            +-------------------+
   CLI ---> |   StyleChecker    | ---> CheckResult[]
            +---------+---------+
                      |
        +-------------+-------------+
        |             |             |
        v             v             v
   check_line_   check_indent   check_naming
     length()        ()             ()
        |             |             |
        v             v             v
   Violation[]   Violation[]   Violation[]
```

## Быстрый старт

```bash
# Клонирование репозитория
git clone https://github.com/your-org/stylecheck.git
cd stylecheck

# Установка в режиме разработки
pip install -e .

# Запуск проверки на собственном коде
python -m stylecheck src/ tests/

# Запуск тестов
pytest
```

## Установка

### Из исходников

```bash
git clone https://github.com/your-org/stylecheck.git
cd stylecheck
pip install -e .
```

### Для разработки

```bash
pip install -e ".[dev]"
pre-commit install
```

## Использование CLI

```bash
# Проверка одного файла
python -m stylecheck path/to/file.py

# Проверка директории (рекурсивно)
python -m stylecheck src/

# Своё значение максимальной длины строки
python -m stylecheck src/ --max-line-length 120

# Тихий режим: только нарушения, без итоговой статистики
python -m stylecheck src/ --quiet
```

**Пример вывода:**

```
src/module.py:15:1: [SC002] Использован символ табуляции в отступе.
src/module.py:42:101: [SC001] Строка слишком длинная: 128 символов (лимит 100)

Проверено файлов: 5 | Ошибок: 1 | Предупреждений: 1
```

**Коды возврата:**

| Код | Значение                              |
|-----|---------------------------------------|
| 0   | Ошибок (ERROR) нет                    |
| 1   | Есть хотя бы одна ошибка (ERROR)      |

## Использование как библиотека

```python
from pathlib import Path
from stylecheck import StyleChecker

checker = StyleChecker(max_line_length=100)
results = checker.check_paths([Path("src/")])

for r in results:
    for v in r.violations:
        print(v.format(str(r.file_path)))

# Либо проверка исходного текста напрямую:
result = checker.check_source("x = 1\n", Path("<stdin>"))
print(result.has_errors, result.error_count, result.warning_count)
```

## Pre-commit hook

В репозитории уже настроен `.pre-commit-config.yaml`. После `pre-commit
install` каждый `git commit` будет запускать stylecheck на изменённых
Python-файлах.

```bash
pip install pre-commit
pre-commit install
pre-commit run --all-files  # ручной запуск
```

Чтобы подключить stylecheck в **другой** репозиторий, добавьте в его
`.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/your-org/stylecheck
    rev: v0.1.0
    hooks:
      - id: stylecheck
        args: [--max-line-length, "100"]
```

## CI/CD

В `.github/workflows/ci.yml` определён конвейер, который на каждый push
и pull_request:

1. Запускает stylecheck на собственном коде (`src/`, `tests/`).
2. Запускает unit-тесты с покрытием.
3. Загружает отчёт покрытия как артефакт.
4. На push в `main` собирает sdist + wheel.

Бейджи вверху этого README отражают статус пайплайна.

## Тестирование

```bash
# Запуск всех тестов
pytest

# С покрытием
pytest --cov=stylecheck --cov-report=term-missing

# Подробный вывод
pytest -v
```

Текущее покрытие — **95%**. Минимум 2 unit-теста на каждое правило
(всего 26 тестов в 5 файлах).

## Правила

| ID    | Имя            | Severity | Описание                                              |
|-------|----------------|----------|-------------------------------------------------------|
| SC001 | Длина строк    | WARNING | Строка длиннее `max_line_length` (по умолчанию 100). |
| SC002 | Отступы        | ERROR   | Табы в отступе или отступ не кратен 4.                |
| SC003 | Нейминг        | WARNING | Имена не соответствуют PEP 8 (snake/Pascal/UPPER).    |
| SC000 | Чтение файла   | ERROR   | Файл не удалось прочитать (внутренний код).           |

## Структура проекта

```
stylecheck/
├── src/stylecheck/           # исходный код модуля
│   ├── __init__.py           # публичный API пакета
│   ├── __main__.py           # точка входа CLI
│   ├── models.py             # Severity, Violation, CheckResult
│   ├── rules.py              # реализация правил SC001-SC003
│   └── checker.py            # движок StyleChecker
├── tests/                    # unit-тесты (26 тестов, 95% coverage)
│   ├── conftest.py
│   ├── test_rules_line_length.py
│   ├── test_rules_indentation.py
│   ├── test_rules_naming.py
│   ├── test_checker.py
│   ├── test_cli.py
│   └── fixtures/             # примеры файлов с нарушениями
│       ├── bad_sample.py
│       └── bad_indent.py
├── docs/                     # документация
│   └── architecture.md       # ER + UML Use Case + UML Sequence
├── .github/
│   ├── workflows/ci.yml      # CI-конвейер GitHub Actions
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   └── feature_request.md
│   └── CODEOWNERS
├── .pre-commit-config.yaml   # конфиг pre-commit
├── .pre-commit-hooks.yaml    # манифест хука для внешних репо
├── CHANGELOG.md              # журнал изменений (Keep a Changelog)
├── pyproject.toml            # конфигурация пакета и pytest
├── requirements-dev.txt
└── README.md
```

## Развитие проекта

1. Создайте ветку по шаблону `feature/ISSUE-ID-short-name`.
2. Сделайте изменения, добавьте тесты.
3. Убедитесь, что `python -m stylecheck src/ tests/` и `pytest` проходят.
4. Откройте Pull Request по шаблону.
5. Получите approve от минимум одного ревьюера.
6. Слияние в `main` только через squash-merge после зелёного CI.

## Лицензия

MIT — см. [LICENSE](LICENSE).
