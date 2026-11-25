# Changelog

Формат: [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/). Версионирование: [SemVer](https://semver.org/lang/ru/).

## [0.1.0] — 2026-11-25

### Added
- FastAPI приложение: эндпоинты `POST /api/v1/check` и `GET /health`.
- Парсер `parser.py`: SHA-256 хеш файла и проверка синтаксиса через `ast`.
- Сервис `checker.py`: проверка стиля через Black и isort.
- SQLAlchemy-модели `CheckSession` и `Violation` с Pydantic-схемами.
- 3 unit-теста: позитивный (чистый код), негативный (неотсортированные импорты), негативный (синтаксическая ошибка).
- Конфигурация pre-commit (Black, isort, pytest).
- CI-конвейер GitHub Actions: Black check, isort check, pytest + coverage.
- Шаблоны PR и Issue.
- README.md с бейджами CI/coverage/Python/FastAPI/License.
- Защита ветки `main`: запрет прямого пуша, обязательный CI и approve.

### Known Limitations
- Поддерживаются только Black и isort; Pylint не используется (упрощение MVP).
- БД по умолчанию — SQLite; аутентификация отсутствует.
- Размер одного файла ограничен 512 КБ.
