# Архитектура модуля stylecheck

Документ описывает архитектуру, модель данных и ключевые сценарии
взаимодействия в модуле автоматической проверки стиля кода `stylecheck`.

---

## 1. Обзор

`stylecheck` — статический анализатор Python-кода, проверяющий три
группы правил PEP 8: длину строк, отступы и нейминг. Модуль
реализован на чистом Python (без внешних зависимостей), работает с
отдельными файлами и директориями, возвращает структурированный
отчёт о нарушениях и может использоваться как CLI-утилита, как
Python-библиотека, а также как pre-commit hook и шаг CI-конвейера.

### Стек технологий

| Компонент         | Технология                                  |
|-------------------|---------------------------------------------|
| Язык              | Python 3.10+                                |
| Парсинг кода      | `ast`, `tokenize` (стандартная библиотека)  |
| Тестирование      | pytest 8.x, pytest-cov                      |
| CI                | GitHub Actions                              |
| Pre-commit        | pre-commit framework, ruff                  |
| Упаковка          | setuptools + pyproject.toml                 |

### Нефункциональные требования

| Категория         | Требование                                                        |
|-------------------|-------------------------------------------------------------------|
| Производительность| Проверка 1000 строк < 1 c на CI-раннере (без внешних зависимостей). |
| Безопасность      | Только чтение файлов; без сетевых вызовов; без `eval`/`exec`.     |
| Надёжность        | Синтаксические ошибки файла не должны ронять проверку.            |
| Совместимость     | Python 3.10, 3.11, 3.12.                                          |
| Расширяемость     | Добавление нового правила = одна функция + регистрация в checker. |
| Покрытие тестами  | ≥ 90% строк кода модуля.                                          |

---

## 2. ER-диаграмма (модель данных)

Модель данных модуля описывает ключевые сущности предметной области:
файл, правило, нарушение и результат проверки.

```mermaid
erDiagram
    FILE ||--o{ CHECK_RESULT : "проверяется"
    RULE ||--o{ VIOLATION : "находит"
    CHECK_RESULT ||--o{ VIOLATION : "содержит"
    SEVERITY ||--o{ VIOLATION : "имеет"

    FILE {
        path Path PK
        content string
        encoding string
    }

    RULE {
        rule_id string PK
        name string
        description string
        default_severity Severity
    }

    VIOLATION {
        rule_id string FK
        line int
        column int
        message string
        severity Severity
        suggestion string
    }

    CHECK_RESULT {
        file_path Path PK
        error_count int
        warning_count int
        has_errors bool
    }

    SEVERITY {
        name string PK
        level int
    }
```

### Описание сущностей

- **FILE** — Python-файл, подаваемый на проверку. Содержит путь и текст.
- **RULE** — правило стиля (SC001/SC002/SC003). Описано идентификатором,
  именем, описанием и серьёзностью по умолчанию.
- **VIOLATION** — конкретное нарушение правила в строке/колонке файла.
  Связывает FILE, RULE и SEVERITY.
- **CHECK_RESULT** — результат проверки одного файла: коллекция
  нарушений с агрегированной статистикой.
- **SEVERITY** — уровень серьёзности: `INFO`, `WARNING`, `ERROR`.

---

## 3. UML Use Case (границы системы, актёры)

```mermaid
flowchart LR
    %% Актёры
    Developer((Developer))
    Reviewer((Reviewer))
    Maintainer((Maintainer))
    CI_Bot((CI Bot))
    Precommit((Pre-commit Hook))

    %% Граница системы
    subgraph SYSTEM [stylecheck]
        UC1([Запустить stylecheck локально])
        UC2([Получить отчёт о нарушениях])
        UC3([Использовать как библиотеку])
        UC4([Запустить в pre-commit])
        UC5([Запустить в CI])
        UC6([Просмотреть результат в PR])
        UC7([Создать релизный тег])
        UC8([Code review PR])
    end

    Developer --> UC1
    Developer --> UC2
    Developer --> UC3
    Developer --> UC4
    Precommit --> UC4
    CI_Bot --> UC5
    Reviewer --> UC6
    Reviewer --> UC8
    Maintainer --> UC7
    UC4 -.-> UC2
    UC5 -.-> UC2
    UC6 -.-> UC2
```

### Описание актёров

| Актёр           | Роль                                                           |
|-----------------|----------------------------------------------------------------|
| Developer       | Пишет код, локально запускает stylecheck, исправляет нарушения.|
| Reviewer        | Проводит code review, смотрит результаты stylecheck в PR.      |
| Maintainer      | Управляет релизами, создаёт теги и Release Notes.              |
| CI Bot          | Запускает stylecheck + тесты на каждый push/PR.                 |
| Pre-commit Hook | Блокирует коммит при наличии ERROR.                            |

### Описание вариантов использования

- **UC1 Запустить stylecheck локально** — `python -m stylecheck path/`.
- **UC2 Получить отчёт о нарушениях** — вывод в stdout с кодом 0/1.
- **UC3 Использовать как библиотеку** — импорт `StyleChecker` в Python-код.
- **UC4 Запустить в pre-commit** — автозапуск на staged-файлах.
- **UC5 Запустить в CI** — шаг в GitHub Actions.
- **UC6 Просмотреть результат в PR** — бейджи и комментарии.
- **UC7 Создать релизный тег** — `git tag v0.1.0`, публикация Release Notes.
- **UC8 Code review PR** — approve / request changes.

---

## 4. UML Sequence (ключевой сценарий взаимодействия)

**Сценарий:** разработчик делает коммит; pre-commit hook запускает
stylecheck; если есть ERROR — коммит отклоняется; после исправления
коммит проходит; push запускает CI; открывается PR; ревьюер
одобряет; изменения сливаются в `main`.

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant PC as Pre-commit Hook
    participant SC as stylecheck
    participant Git as Git
    participant CI as CI (GitHub Actions)
    participant PR as Pull Request
    actor Rev as Reviewer

    Dev->>Git: git add + git commit
    Git->>PC: trigger pre-commit
    PC->>SC: stylecheck <staged .py files>
    SC-->>PC: violations[] + exit code
    alt exit code = 1 (есть ERROR)
        PC-->>Git: reject commit
        Git-->>Dev: commit failed
        Dev->>Dev: исправляет нарушения
        Dev->>Git: повторный commit
    else exit code = 0
        PC-->>Git: allow commit
        Git-->>Dev: commit success
    end

    Dev->>Git: git push origin feature/...
    Git->>CI: webhook push
    CI->>SC: stylecheck src/ tests/
    SC-->>CI: violations[] + exit code
    CI->>CI: pytest --cov
    CI-->>PR: статус checks ✓ / ✗

    Dev->>PR: открыть Pull Request
    PR->>Rev: запрос на review
    Rev->>PR: approve / request changes
    alt request changes
        Rev-->>Dev: правки
        Dev->>PR: новый push
    else approve
        Rev->>PR: approve
        PR->>Git: merge в main (squash)
        Git->>CI: пост-мердж хук (опционально)
    end
```

---

## 5. Компонентная диаграмма

```mermaid
flowchart TB
    subgraph CLI [CLI Layer]
        MAIN[__main__.py<br/>argparse]
    end

    subgraph CORE [Core Layer]
        CHECKER[StyleChecker<br/>движок]
        RULES[rules.py<br/>SC001, SC002, SC003]
        MODELS[models.py<br/>Violation, CheckResult]
    end

    subgraph INFRA [Infrastructure]
        PRECOMMIT[.pre-commit-config.yaml]
        CI[.github/workflows/ci.yml]
    end

    MAIN --> CHECKER
    CHECKER --> RULES
    RULES --> MODELS
    CHECKER --> MODELS
    PRECOMMIT --> MAIN
    CI --> MAIN
    CI --> TESTS[pytest]
```

---

## 6. Жизненный цикл проверки

1. **Инициализация**: `StyleChecker(max_line_length=100)`.
2. **Получение путей**: `check_paths([Path(...)])` — обход файлов/директорий.
3. **Чтение файла**: `Path.read_text(encoding="utf-8")`.
4. **Разбиение на строки**: `source.splitlines()`.
5. **Применение правил**:
   - `check_line_length(lines, max_length)` → SC001.
   - `check_indentation(lines)` → SC002.
   - `check_naming(source)` → SC003 (через `ast.parse` + `tokenize`).
6. **Агрегация**: `CheckResult.violations` собирается в список.
7. **Форматирование**: `format_results(results)` → текстовый отчёт.
8. **Код возврата**: `1` если есть ERROR, иначе `0`.

---

## 7. Стратегия расширения

Добавление нового правила **SC00X** требует:

1. Функции в `rules.py`, возвращающей `Iterable[Violation]`.
2. Вызова этой функции в `StyleChecker.check_source`.
3. Минимум 2 unit-тестов на новое правило.
4. Строки в `CHANGELOG.md` и в таблице правил `README.md`.

Никаких изменений в `models.py` или `__main__.py` не требуется —
архитектура остаётся обратно совместимой.
