"""Modelos Tópico (assunto consolidado) e relação Tópico-Notícia."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_date: Mapped[date] = mapped_column(Date, index=True)
    rank: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    category: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    score: Mapped[float] = mapped_column(Float)
    news_count: Mapped[int] = mapped_column(Integer)
    sources_count: Mapped[int] = mapped_column(Integer)
    summary_method: Mapped[str] = mapped_column(String(20), default="extractive")
    analyzed_at: Mapped[datetime] = mapped_column(DateTime)

    news_links = relationship("TopicNews", back_populates="topic", cascade="all, delete-orphan")


class TopicNews(Base):
    __tablename__ = "topic_news"

    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True)
    news_id: Mapped[int] = mapped_column(ForeignKey("news.id", ondelete="CASCADE"), primary_key=True)

    topic = relationship("Topic", back_populates="news_links")
    news = relationship("News", back_populates="topics")
