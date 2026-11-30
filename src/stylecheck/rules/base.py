"""Базовый класс правила и реестр правил.

Каждое правило реализует интерфейс :class:`Rule`:

* ``id`` — короткий идентификатор (``EC001``, ``PY001`` и т.д.);
* ``languages`` — множество языков, к которым применяется;
* ``check(content, ctx)`` — возвращает список :class:`Violation`;
* ``fix(content, ctx)`` — возвращает исправленный контент (или тот же).

Реестр :data:`RULES` заполняется при импорте подмодулей
:mod:`stylecheck.rules.editorconfig`, :mod:`stylecheck.rules.python`,
:mod:`stylecheck.rules.javascript`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from stylecheck.config import EditorConfigSection
from stylecheck.core import Violation


@dataclass
class RuleContext:
    """Контекст проверки файла: путь, секция .editorconfig, язык."""

    path: Path
    content: str
    section: EditorConfigSection
    language: str


class Rule(ABC):
    """Базовый класс правила стиля кода."""

    id: str = ""
    description: str = ""
    languages: tuple[str, ...] = ()

    @abstractmethod
    def check(self, ctx: RuleContext) -> list[Violation]:
        """Возвращает список нарушений для файла ``ctx``."""

    def fix(self, ctx: RuleContext) -> tuple[str, list[Violation]]:
        """Применяет автоисправление.

        Возвращает кортеж ``(новый_контент, оставшиеся_нарушения)``.
        Реализация по умолчанию ничего не делает.
        """

        return ctx.content, self.check(ctx)


# ---------------- Реестр правил ----------------

_REGISTRY: dict[str, Rule] = {}


def register(rule_cls: type[Rule]) -> type[Rule]:
    """Регистрирует экземпляр правила в глобальном реестре.

    Декоратор возвращает сам класс, чтобы его можно было импортировать
    и инстанцировать в тестах. В реестре хранится готовый экземпляр, чтобы
    runner мог вызывать ``rule.check(ctx)`` без дополнительной инициализации.
    """

    instance = rule_cls()
    if not instance.id:
        raise ValueError(f"Rule без id: {instance!r}")
    if instance.id in _REGISTRY:
        raise ValueError(f"Дублирование id правила: {instance.id}")
    _REGISTRY[instance.id] = instance
    return rule_cls


def get_rule(rule_id: str) -> Rule | None:
    return _REGISTRY.get(rule_id)


def all_rules() -> Iterable[Rule]:
    return _REGISTRY.values()


def rules_for_language(language: str) -> list[Rule]:
    return [r for r in _REGISTRY.values() if language in r.languages]
