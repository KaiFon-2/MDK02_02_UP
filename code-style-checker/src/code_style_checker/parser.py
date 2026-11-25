"""Простой парсер исходного кода.

Ответственность:
    * Вычислить SHA-256 хеш файла (для дедупликации).
    * Проверить синтаксис через ast.parse, вернуть ошибки.
"""

from __future__ import annotations

import ast
import hashlib
from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class ParseResult:
    """Результат парсинга файла."""

    file_hash: str
    syntax_errors: List[str] = field(default_factory=list)


def parse_source(file_path: str, source: str) -> ParseResult:
    """Разобрать исходный код: вычислить хеш и проверить синтаксис.

    Args:
        file_path: имя файла (для сообщений об ошибках).
        source: текст исходного кода (UTF-8).

    Returns:
        ParseResult с хешем SHA-256 и списком синтаксических ошибок.
    """
    file_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()
    syntax_errors: List[str] = []

    try:
        ast.parse(source, filename=file_path)
    except SyntaxError as exc:
        syntax_errors.append(f"line {exc.lineno or 0}: {exc.msg}")

    return ParseResult(file_hash=file_hash, syntax_errors=syntax_errors)
