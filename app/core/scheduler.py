"""Agendamento automático (APScheduler) de coleta + análise."""
import logging
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler

from app.config.settings import get_settings
from app.database.connection import SessionLocal
from app.services.collection_service import CollectionService
from app.services.trend_service import TrendService

logger = logging.getLogger(__name__)
_scheduler: Optional[BackgroundScheduler] = None


def run_pipeline() -> None:
    """Coleta e analisa. Cria sua própria sessão de banco."""
    with SessionLocal() as db:
        try:
            CollectionService().run(db)
            TrendService().run_analysis(db)
        except Exception:  # não derruba o agendador
            logger.exception("Falha no pipeline agendado")


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.scheduler_enabled or _scheduler:
        return
    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        run_pipeline, "interval", minutes=settings.collect_interval_minutes,
        id="pipeline", max_instances=1, coalesce=True,
    )
    _scheduler.start()
    logger.info("Agendador iniciado (a cada %s min)", settings.collect_interval_minutes)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
