# Branch Protection Rules — настройка

Документ описывает требуемые правила защиты веток в репозитории
`stylecheck` на GitHub/GitLab. Эти правила соответствуют Задаче 2
исходного задания.

## Правила для ветки `main`

| Правило                                  | Значение |
|------------------------------------------|----------|
| Require pull request before merging      | Вкл      |
| Required approving reviews               | 1        |
| Dismiss stale pull request approvals     | Вкл      |
| Require review from Code Owners          | Вкл      |
| Require status checks to pass            | Вкл      |
| Required status checks                   | `Lint + Tests (Python 3.12)` |
| Require branches to be up to date        | Вкл      |
| Require conversation resolution          | Вкл      |
| Require linear history                   | Вкл (squash merge) |
| Do not allow bypassing the above         | Вкл      |
| Restrict who can push to matching        | Никто (только через PR) |

## Правила для шаблона `feature/**`

| Правило                                  | Значение |
|------------------------------------------|----------|
| Require status checks to pass            | Вкл      |
| Required status checks                   | `Lint + Tests (Python 3.10)` |
| Allow force pushes                       | Выкл     |
| Allow deletions                          | Выкл     |

## Как настроить на GitHub

1. **Settings → Branches → Add branch protection rule**.
2. Branch name pattern: `main`.
3. Поставить галочки согласно таблице выше.
4. Сохранить.
5. Повторить для шаблона `feature/**`.

## Как настроить на GitLab (Protected Branches)

1. **Settings → Repository → Protected branches**.
2. Branch: `main`, Allowed to merge: Maintainers, Allowed to push: No one.
3. Включить **Pipelines must succeed**.
4. Включить **All threads must be resolved**.
5. Сохранить.

## Соглашение об именовании веток

| Шаблон                      | Назначение                      |
|-----------------------------|---------------------------------|
| `feature/ISSUE-ID-name`     | Новая функциональность          |
| `bugfix/ISSUE-ID-name`      | Исправление бага                |
| `refactor/ISSUE-ID-name`    | Рефакторинг                     |
| `docs/ISSUE-ID-name`        | Только документация             |
| `release/vX.Y.Z`            | Подготовка релиза               |

## Соглашение о коммитах (Conventional Commits)

```
<type>(<scope>): <subject>

<body>

<footer>
```

- `type`: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `breaking`.
- `scope`: `rules`, `checker`, `cli`, `ci`, `docs` и т.д.
- `subject`: короткое описание в настоящем времени, со строчной буквы.

Пример: `feat(rules): добавить правило SC004 — trailing whitespace`.
