"""Formato de saída (View) dos trend topics."""
from datetime import date as date_type
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from app.models.topic import Topic


class ArticleRef(BaseModel):
    title: str
    source: str
    url: str


class TopicOut(BaseModel):
    rank: int
    title: str
    summary: str
    category: Optional[str] = None
    score: float
    sources_count: int
    news_count: int
    sources: List[str]
    articles: List[ArticleRef]
    summary_method: str


class TrendsResponse(BaseModel):
    status: str = "success"
    date: date_type
    total_topics: int
    topics: List[TopicOut]
    message: Optional[str] = None


class AnalysisRunResponse(BaseModel):
    status: str
    date: Optional[date_type] = None
    total_topics: Optional[int] = None
    collection: Optional[Dict[str, Any]] = None
    message: Optional[str] = None


def topic_to_view(topic: Topic) -> TopicOut:
    news = [link.news for link in topic.news_links if link.news]
    news.sort(key=lambda n: n.published_at, reverse=True)
    return TopicOut(
        rank=topic.rank, title=topic.title, summary=topic.summary, category=topic.category,
        score=topic.score, sources_count=topic.sources_count, news_count=topic.news_count,
        sources=sorted({n.source for n in news}),
        articles=[ArticleRef(title=n.title, source=n.source, url=n.url) for n in news],
        summary_method=topic.summary_method,
    )


def build_trends_response(day: date_type, topics: List[Topic]) -> TrendsResponse:
    views = [topic_to_view(t) for t in topics]
    message = None if views else "Nenhuma análise para esta data. Execute POST /analysis/run."
    return TrendsResponse(date=day, total_topics=len(views), topics=views, message=message)
