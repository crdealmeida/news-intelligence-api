"""Modelo Notícia coletada."""
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class News(Base):
    __tablename__ = "news"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(120), index=True)
    category: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    url: Mapped[str] = mapped_column(String(1000), unique=True)
    title_hash: Mapped[str] = mapped_column(String(64), index=True)
    prominence: Mapped[float] = mapped_column(Float, default=0.5)  # 1 = topo do feed
    published_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime)

    topics = relationship("TopicNews", back_populates="news", cascade="all, delete-orphan")
