"""SQLAlchemy-модели и инициализация БД.

Две сущности:
    CheckSession 1 ── * Violation
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


class Base(DeclarativeBase):
    """Базовый класс моделей."""


class CheckSession(Base):
    """Сессия проверки — однократный запуск линтеров по набору файлов."""

    __tablename__ = "check_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    file_path: Mapped[str] = mapped_column(String(256), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    violations_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    violations: Mapped[List["Violation"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class Violation(Base):
    """Конкретное нарушение стиля в файле."""

    __tablename__ = "violations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("check_sessions.id", ondelete="CASCADE"), nullable=False
    )
    line: Mapped[int] = mapped_column(Integer, nullable=False)
    column: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)

    session: Mapped["CheckSession"] = relationship(back_populates="violations")


# ───────────────────────────────────────────────
# Pydantic-схемы для API
# ───────────────────────────────────────────────
class ViolationOut(BaseModel):
    line: int
    column: int = 0
    code: str
    message: str
    source: str

    model_config = {"from_attributes": True}


class CheckResponse(BaseModel):
    session_id: int
    file_path: str
    file_hash: str
    violations_count: int
    violations: List[ViolationOut]

    model_config = {"from_attributes": True}


# ───────────────────────────────────────────────
# Инициализация БД
# ───────────────────────────────────────────────
DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "checker.db"

_engine = None
_SessionLocal: Optional[sessionmaker] = None


def init_engine(db_url: Optional[str] = None) -> None:
    """Инициализировать движок БД."""
    global _engine, _SessionLocal
    if db_url is None:
        DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        db_url = f"sqlite:///{DEFAULT_DB_PATH}"
    _engine = create_engine(db_url, future=True)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)


def get_db():
    """FastAPI-зависимость: сессия БД на запрос."""
    if _SessionLocal is None:
        init_engine()
    assert _SessionLocal is not None
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_all() -> None:
    """Создать таблицы (DDL)."""
    if _engine is None:
        init_engine()
    Base.metadata.create_all(_engine)
