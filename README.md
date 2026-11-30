# stylecheck

[![CI](https://github.com/super122gg/stylecheck/actions/workflows/ci.yml/badge.svg)](https://github.com/super122gg/stylecheck/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/coverage-91%25-brightgreen)](https://github.com/super122gg/stylecheck)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.1.0-blue)](CHANGELOG.md)

**stylecheck** — настраиваемый модуль автоматической проверки стиля кода и
форматирования. Поддерживает несколько языков (Python, JavaScript/TypeScript),
читает правила из `.editorconfig` и `pyproject.toml`, умеет автоматически
исправлять нарушения и формирует отчёты в форматах `text` / `json` / `html`
для локального запуска и CI-конвейеров.

Разработан в рамках учебной практики **УП 02.02 «Инструментальные средства
разработки программных модулей»** (МДК 02.02) Костромского политехнического
колледжа, специальность 09.02.07 «Информационные системы и программирование».

## Ключевые возможности

- **Конфигурируемые правила** — единый источник истины: `.editorconfig`
  (отступы, EOL, trailing whitespace, финальный перевод строки, длина строки)
  + `pyproject.toml` (включения/исключения, репортёр по умолчанию).
- **Автофикс при коммите** — `pre-commit` хук автоматически исправляет
  нарушения перед коммитом (trailing whitespace, EOL, отступы, кавычки).
- **Отчёт о нарушениях в CI** — JSON и HTML репортёры с артефактами сборки
  в GitHub Actions, удобные для аннотаций к Pull Request.
- **Поддержка нескольких языков** — Python (правила `PY001`–`PY006`),
  JavaScript/TypeScript (правила `JS001`–`JS006`), общие правила из
  `.editorconfig` (`EC001`–`EC006`).

## Архитектура

```
stylecheck/
├── src/stylecheck/
│   ├── __init__.py         # публичный API: run, Config, Report
│   ├── core.py             # Severity, Violation, FileReport, Report
│   ├── config.py           # загрузка .editorconfig + pyproject.toml
│   ├── rules/
│   │   ├── base.py         # Rule, RuleContext, реестр правил
│   │   ├── editorconfig.py # EC001-EC006: кросс-языковые правила
│   │   ├── python.py       # PY001-PY006: PEP 8 / black / isort
│   │   └── javascript.py   # JS001-JS006: Prettier / ESLint
│   ├── reporters/
│   │   ├── text.py         # консольный вывод (flake8-стиль)
│   │   ├── json.py         # CI--friendly JSON
│   │   └── html.py         # HTML-отчёт как артефакт сборки
│   ├── runner.py           # обход файлов, применение правил
│   └── cli.py              # CLI: stylecheck check/fix [PATHS]
├── tests/                  # 50+ unit-тестов, покрытие 91%
├── docs/                   # ER, UML Use Case, UML Sequence
├── .editorconfig           # конфиг правил стиля
├── .pre-commit-config.yaml # хуки для автофикса при коммите
└── .github/workflows/ci.yml# CI: lint + test (3.10/3.11/3.12) + self-check
```

## Установка

```bash
git clone https://github.com/super122gg/stylecheck.git
cd stylecheck
pip install -e ".[dev]"
pre-commit install
```

## Использование

### Локальная проверка

```bash
# Проверка директории в текстовом формате
stylecheck check src tests

# JSON-отчёт для парсинга в скриптах
stylecheck --reporter=json check src > report.json

# HTML-отчёт как артефакт
stylecheck --reporter=html -o report.html check src

# Автоисправление (перезаписывает файлы)
stylecheck --fix check src tests
```

### CI (GitHub Actions)

Модуль самопроверяется в каждом Pull Request — см. `.github/workflows/ci.yml`.
Job `stylecheck-self` прогоняет `stylecheck` на собственной кодовой базе и
загружает HTML-отчёт как артефакт сборки.

### pre-commit hook

После `pre-commit install` каждый `git commit` запускает:

- `trailing-whitespace` / `end-of-file-fixer` — базовые правки;
- `black` / `isort` / `flake8` — стиль Python;
- `prettier` — стиль JS/TS/CSS/Markdown;
- `stylecheck` — собственные правила модуля на всех текстовых файлах.

## Правила

| ID    | Язык     | Описание                                            | Fix |
|-------|----------|-----------------------------------------------------|-----|
| EC001 | все      | конец строки (LF / CRLF / CR)                       | ✅  |
| EC002 | все      | стиль отступа (space / tab)                         | ✅  |
| EC003 | все      | ширина отступа кратна `indent_size`                 | ✅  |
| EC004 | все      | trailing whitespace                                 | ✅  |
| EC005 | все      | финальный перевод строки                            | ✅  |
| EC006 | все      | длина строки ≤ `max_line_length`                    | ❌  |
| PY001 | Python   | отступ 4 пробела (PEP 8)                            | ✅  |
| PY002 | Python   | порядок импортов: stdlib → third-party → local      | ❌  |
| PY003 | Python   | запрет `from X import *`                            | ❌  |
| PY004 | Python   | 2 пустые строки между определениями                 | ❌  |
| PY005 | Python   | лишняя trailing запятая в однострочном вызове       | ✅  |
| PY006 | Python   | запрет `print()` в исходниках                       | ❌  |
| JS001 | JS/TS    | отступ 2 пробела (Prettier)                         | ✅  |
| JS002 | JS/TS    | точка с запятой в конце оператора                   | ✅  |
| JS003 | JS/TS    | одинарные кавычки (Prettier)                        | ✅  |
| JS004 | JS/TS    | trailing comma в многострочных коллекциях           | ❌  |
| JS005 | JS/TS    | запрет `var` (использовать `let` / `const`)         | ❌  |
| JS006 | JS/TS    | строгое равенство `===` / `!==`                     | ❌  |

## Команда

- **Абдуллаев И.А.** — разработчик (DEV), GitHub: [super122gg](https://github.com/super122gg)
- **Васильев Н.С.** — тестировщик (QA), GitHub: [NikitaV2247](https://github.com/NikitaV2247)
- **Сорокина Ж.С.** — руководитель практики

## Лицензия

MIT — см. [LICENSE](LICENSE).
