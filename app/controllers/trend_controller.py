"""Controller de tendências e execução da análise."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.core.scheduler import run_pipeline
from app.database.connection import get_db
from app.services.collection_service import CollectionService
from app.services.trend_service import TrendService
from app.utils.date_utils import today_brt
from app.views.trend_view import AnalysisRunResponse, TrendsResponse, build_trends_response

router = APIRouter(tags=["trends"])


@router.get("/trends/today", response_model=TrendsResponse, summary="Trend topics do dia")
def trends_today(db: Session = Depends(get_db)) -> TrendsResponse:
    day = today_brt()
    return build_trends_response(day, TrendService().get_topics(db, day))


@router.get("/trends/{day}", response_model=TrendsResponse, summary="Trend topics de uma data (AAAA-MM-DD)")
def trends_by_date(day: date, db: Session = Depends(get_db)) -> TrendsResponse:
    return build_trends_response(day, TrendService().get_topics(db, day))


@router.post("/analysis/run", response_model=AnalysisRunResponse, summary="Coletar e analisar agora")
def run_analysis(
    background_tasks: BackgroundTasks,
    collect: bool = Query(True, description="Coletar notícias antes de analisar"),
    background: bool = Query(False, description="Executar em segundo plano e responder já"),
    db: Session = Depends(get_db),
) -> AnalysisRunResponse:
    if background:
        background_tasks.add_task(run_pipeline)
        return AnalysisRunResponse(status="accepted", message="Processamento iniciado em segundo plano.")

    stats = CollectionService().run(db) if collect else None
    topics = TrendService().run_analysis(db)
    return AnalysisRunResponse(
        status="success", date=today_brt(), total_topics=len(topics), collection=stats
    )
