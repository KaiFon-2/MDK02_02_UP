"""Конфигурация pytest для тестов stylecheck."""

import sys
from pathlib import Path

import pytest

# Добавляем src в sys.path, чтобы импортировать stylecheck без установки
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


@pytest.fixture
def fixtures_dir() -> Path:
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def bad_python(fixtures_dir: Path) -> str:
    return (fixtures_dir / "bad_python.py").read_text(encoding="utf-8")


@pytest.fixture
def good_python(fixtures_dir: Path) -> str:
    return (fixtures_dir / "good_python.py").read_text(encoding="utf-8")


@pytest.fixture
def bad_js(fixtures_dir: Path) -> str:
    return (fixtures_dir / "bad_javascript.js").read_text(encoding="utf-8")


@pytest.fixture
def good_js(fixtures_dir: Path) -> str:
    return (fixtures_dir / "good_javascript.js").read_text(encoding="utf-8")
