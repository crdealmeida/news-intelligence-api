"""Formato de saída (View) das notícias."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class NewsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source: str
    category: Optional[str] = None
    url: str
    published_at: datetime
    content: Optional[str] = None


class NewsListResponse(BaseModel):
    status: str = "success"
    total: int
    items: List[NewsOut]
