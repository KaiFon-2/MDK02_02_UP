"""FastAPI приложение.

Запуск::

    uvicorn code_style_checker.app:app --reload --port 8000
"""

from __future__ import annotations

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from code_style_checker import __version__
from code_style_checker.checker import check
from code_style_checker.models import (
    CheckResponse,
    CheckSession,
    Violation,
    create_all,
    get_db,
)

app = FastAPI(
    title="Code Style Checker",
    version=__version__,
    description="Web-сервис проверки стиля Python-кода через Black и isort.",
)


@app.on_event("startup")
def _on_startup() -> None:  # pragma: no cover
    create_all()


@app.get("/health", tags=["meta"])
def health() -> dict:
    """Health-check."""
    return {"status": "ok", "version": __version__}


@app.post("/api/v1/check", response_model=CheckResponse, tags=["code-style"])
async def check_file(
    file: UploadFile = File(...),
    line_length: int = Form(88),
    db: Session = Depends(get_db),
) -> CheckResponse:
    """Проверить .py файл через Black и isort."""
    if not file.filename or not file.filename.endswith(".py"):
        raise HTTPException(status_code=400, detail="Требуется файл с расширением .py")

    source = (await file.read()).decode("utf-8")
    result = check(file.filename, source, line_length=line_length)

    session = CheckSession(
        file_path=result.file_path,
        file_hash=result.file_hash,
        violations_count=result.violations_count,
    )
    db.add(session)
    db.flush()
    for v in result.violations:
        db.add(Violation(
            session_id=session.id,
            line=v.line, column=v.column,
            code=v.code, message=v.message, source=v.source,
        ))
    db.commit()

    return CheckResponse(
        session_id=session.id,
        file_path=result.file_path,
        file_hash=result.file_hash,
        violations_count=result.violations_count,
        violations=result.violations,
    )
