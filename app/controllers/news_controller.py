"""Controller de notícias coletadas."""
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.database.connection import get_db
from app.repositories.news_repository import NewsRepository
from app.utils.date_utils import utcnow
from app.views.news_view import NewsListResponse, NewsOut

router = APIRouter(prefix="/news", tags=["news"])


@router.get("", response_model=NewsListResponse, summary="Consultar notícias coletadas")
def list_news(
    hours: int = Query(None, ge=1, le=168, description="Janela em horas (padrão: configuração)"),
    source: Optional[str] = Query(None, description="Filtrar por portal"),
    category: Optional[str] = Query(None, description="Filtrar por categoria"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> NewsListResponse:
    hours = hours or get_settings().collect_window_hours
    since = utcnow() - timedelta(hours=hours)
    items = NewsRepository(db).list_between(
        since, source=source, category=category, limit=limit, offset=offset
    )
    return NewsListResponse(total=len(items), items=[NewsOut.model_validate(n) for n in items])
