"""Acesso a dados de notícias."""
from datetime import datetime
from typing import Iterable, List, Optional, Sequence, Set

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.collectors.base import RawArticle
from app.models.news import News
from app.utils.date_utils import utcnow
from app.utils.text_utils import title_hash


class NewsRepository:
    def __init__(self, db: Session):
        self.db = db

    def add_many(self, articles: Iterable[RawArticle]) -> int:
        """Grava só o que ainda não existe (mesma URL ou mesmo título na mesma fonte)."""
        articles = list(articles)
        if not articles:
            return 0
        urls = [a.url for a in articles]
        hashes = [title_hash(a.title) for a in articles]

        known_urls: Set[str] = set(
            self.db.scalars(select(News.url).where(News.url.in_(urls))).all()
        )
        known_keys: Set[tuple] = set(
            self.db.execute(
                select(News.source, News.title_hash).where(News.title_hash.in_(hashes))
            ).all()
        )

        now = utcnow()
        inserted = 0
        for art, h in zip(articles, hashes):
            if art.url in known_urls or (art.source, h) in known_keys:
                continue
            self.db.add(
                News(
                    title=art.title, content=art.content, source=art.source,
                    category=art.category, url=art.url, title_hash=h,
                    prominence=art.prominence, published_at=art.published_at or now,
                    collected_at=now,
                )
            )
            known_urls.add(art.url)
            known_keys.add((art.source, h))
            inserted += 1
        self.db.commit()
        return inserted

    def list_between(
        self,
        since: datetime,
        until: Optional[datetime] = None,
        source: Optional[str] = None,
        category: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[News]:
        stmt = select(News).where(News.published_at >= since)
        if until:
            stmt = stmt.where(News.published_at < until)
        if source:
            stmt = stmt.where(News.source == source)
        if category:
            stmt = stmt.where(News.category == category)
        stmt = stmt.order_by(News.published_at.desc()).offset(offset)
        if limit:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).all())

    def count(self) -> int:
        return int(self.db.scalar(select(func.count()).select_from(News)) or 0)

    def get_many(self, ids: Sequence[int]) -> List[News]:
        return list(self.db.scalars(select(News).where(News.id.in_(ids))).all())

    def new_only(self, articles: Iterable[RawArticle]) -> List[RawArticle]:
        """Filtra as notícias cuja URL ainda não está no banco."""
        articles = list(articles)
        if not articles:
            return []
        known = set(
            self.db.scalars(select(News.url).where(News.url.in_([a.url for a in articles]))).all()
        )
        return [a for a in articles if a.url not in known]
