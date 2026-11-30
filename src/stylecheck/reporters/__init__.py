"""Реестр репортёров."""

from stylecheck.reporters.base import Reporter
from stylecheck.reporters.text import TextReporter
from stylecheck.reporters.json import JsonReporter
from stylecheck.reporters.html import HtmlReporter

_REGISTRY: dict[str, type[Reporter]] = {}


def register(name: str):
    def _wrap(cls: type[Reporter]) -> type[Reporter]:
        _REGISTRY[name] = cls
        return cls
    return _wrap


def get_reporter(name: str) -> Reporter:
    """Возвращает экземпляр репортёра по имени.

    Поддерживаемые имена: ``text`` (по умолчанию), ``json``, ``html``.
    """

    name = (name or "text").lower()
    cls = _REGISTRY.get(name)
    if cls is None:
        raise ValueError(
            f"Неизвестный репортёр '{name}'. Доступны: "
            f"{', '.join(sorted(_REGISTRY))}"
        )
    return cls()


def available_reporters() -> list[str]:
    return sorted(_REGISTRY)


# Регистрация встроенных репортёров
register("text")(TextReporter)
register("json")(JsonReporter)
register("html")(HtmlReporter)

__all__ = [
    "Reporter",
    "TextReporter",
    "JsonReporter",
    "HtmlReporter",
    "get_reporter",
    "available_reporters",
]
