# code-style-checker

> Web-сервис проверки стиля Python-кода через Black и isort.

![CI](https://img.shields.io/github/actions/workflow/status/practice-team/code-style-checker/ci.yml?branch=main&label=CI)
![Coverage](https://img.shields.io/codecov/c/github/practice-team/code-style-checker)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688)
![License](https://img.shields.io/badge/license-MIT-green)
![Version](https://img.shields.io/badge/version-0.1.0-blue)

## Назначение

Принимает `.py` файл через REST API, прогоняет Black и isort, возвращает список нарушений стиля. История проверок сохраняется в БД (SQLite).

## Установка

```bash
git clone https://github.com/practice-team/code-style-checker.git
cd code-style-checker
pip install -e ".[dev]"
pre-commit install
```

## Запуск

```bash
uvicorn code_style_checker.app:app --reload --port 8000
# Swagger UI: http://localhost:8000/docs
```

## Пример API

```bash
curl -X POST http://localhost:8000/api/v1/check \
  -F "file=@src/example.py" \
  -F "line_length=88"
```

## Тесты

```bash
pytest --cov=src --cov-report=term-missing
```

## Структура проекта

```
src/code_style_checker/
├── __init__.py    # версия пакета
├── app.py         # FastAPI приложение (эндпоинты /check, /health)
├── models.py      # SQLAlchemy-модели (CheckSession, Violation) + Pydantic-схемы
├── parser.py      # Парсер: SHA-256 + проверка синтаксиса (ast)
└── checker.py     # Проверка стиля через Black + isort
```

## Git-политика

- Ветвь `main` защищена: прямой push запрещён
- Merge требует: ✓ CI passing, ✓ 1 approve, ✓ branch up-to-date
- Feature-ветки: `feature/ISSUE-ID-short-name`
- Pre-commit hooks: Black, isort, pytest
