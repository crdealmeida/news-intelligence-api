"""Ponto de entrada da API.  Execute:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.config.settings import get_settings
from app.controllers import news_controller, trend_controller
from app.core.logging_config import setup_logging
from app.core.scheduler import start_scheduler, stop_scheduler
from app.database.connection import engine, init_db

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Identifica os principais assuntos do noticiário do dia e gera resumos objetivos.",
    lifespan=lifespan,
)
app.include_router(news_controller.router)
app.include_router(trend_controller.router)


@app.get("/health", tags=["health"], summary="Verificar disponibilidade")
def health() -> dict:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": db_ok, "version": settings.app_version}
