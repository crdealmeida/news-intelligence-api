"""Coletor de feeds RSS/Atom."""
import logging
from typing import Any, Dict, List, Optional, Union

import feedparser
import httpx

from app.collectors.base import RawArticle
from app.config.settings import get_settings
from app.core.exceptions import CollectorError
from app.utils.date_utils import struct_to_utc, utcnow
from app.utils.text_utils import strip_html

logger = logging.getLogger(__name__)


def parse_feed_content(
    content: Union[bytes, str], source: Dict[str, Any], max_items: int
) -> List[RawArticle]:
    """Converte o XML do feed em RawArticle (função pura, fácil de testar)."""
    parsed = feedparser.parse(content)
    entries = parsed.entries[:max_items]
    total = max(len(entries), 1)
    articles: List[RawArticle] = []

    for idx, entry in enumerate(entries):
        title = strip_html(entry.get("title", ""))
        link = (entry.get("link") or "").strip()
        if not title or not link:
            continue
        summary = entry.get("summary") or ""
        if not summary and entry.get("content"):
            summary = entry["content"][0].get("value", "")
        published = (
            struct_to_utc(entry.get("published_parsed"))
            or struct_to_utc(entry.get("updated_parsed"))
            or utcnow()
        )
        articles.append(
            RawArticle(
                title=title,
                url=link,
                source=source["name"],
                category=source.get("category"),
                content=strip_html(summary),
                published_at=published,
                prominence=1.0 - (idx / total),  # topo do feed = mais destaque
            )
        )
    return articles


def collect_rss(source: Dict[str, Any], client: Optional[httpx.Client] = None) -> List[RawArticle]:
    settings = get_settings()
    own_client = client is None
    client = client or httpx.Client(
        timeout=settings.http_timeout,
        follow_redirects=True,
        headers={"User-Agent": settings.http_user_agent},
    )
    try:
        response = client.get(source["url"])
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise CollectorError(f"RSS '{source['name']}' falhou: {exc}") from exc
    finally:
        if own_client:
            client.close()

    articles = parse_feed_content(response.content, source, settings.max_items_per_source)
    logger.info("RSS %s: %d itens", source["name"], len(articles))
    return articles
