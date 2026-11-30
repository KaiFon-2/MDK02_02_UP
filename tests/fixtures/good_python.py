"""Хороший Python-файл: проходит все правила без нарушений."""
import json
import os
import sys
from pathlib import Path
from typing import Iterable


def first(items: Iterable[int]) -> int | None:
    """Возвращает первый элемент или None."""
    for item in items:
        return item
    return None


def second(items: Iterable[int]) -> int | None:
    """Возвращает второй элемент или None."""
    iterator = iter(items)
    next(iterator, None)
    return next(iterator, None)
