"""Acesso a dados de tópicos (assuntos consolidados)."""
from datetime import date
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.topic import Topic, TopicNews


class TopicRepository:
    def __init__(self, db: Session):
        self.db = db

    def replace_for_date(self, day: date, rows: List[Dict[str, Any]]) -> List[Topic]:
        """Apaga a análise do dia e grava a nova (cada execução substitui a anterior)."""
        for old in self.db.scalars(select(Topic).where(Topic.analysis_date == day)).all():
            self.db.delete(old)
        self.db.flush()

        created: List[Topic] = []
        for row in rows:
            news_ids = row.pop("news_ids")
            topic = Topic(analysis_date=day, **row)
            topic.news_links = [TopicNews(news_id=nid) for nid in news_ids]
            self.db.add(topic)
            created.append(topic)
        self.db.commit()
        return created

    def list_by_date(self, day: date, limit: Optional[int] = None) -> List[Topic]:
        stmt = (
            select(Topic)
            .where(Topic.analysis_date == day)
            .order_by(Topic.rank)
            .options(selectinload(Topic.news_links).selectinload(TopicNews.news))
        )
        if limit:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).all())

    def latest_date(self) -> Optional[date]:
        return self.db.scalar(select(func.max(Topic.analysis_date)))
