"""Extração do texto principal de páginas web (opcional, via trafilatura)."""
import logging
from typing import Iterable, Optional

import httpx
import trafilatura

from app.collectors.base import RawArticle
from app.config.settings import get_settings
from app.utils.text_utils import truncate

logger = logging.getLogger(__name__)


def fetch_full_text(url: str, client: httpx.Client) -> Optional[str]:
    try:
        response = client.get(url)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.debug("Falha ao baixar %s: %s", url, exc)
        return None
    return trafilatura.extract(response.text, include_comments=False, include_tables=False)


def enrich_with_full_text(articles: Iterable[RawArticle], limit: int = 40) -> None:
    """Substitui o resumo do feed pelo trecho inicial da matéria (até `limit` itens)."""
    settings = get_settings()
    with httpx.Client(
        timeout=settings.http_timeout, follow_redirects=True,
        headers={"User-Agent": settings.http_user_agent},
    ) as client:
        for count, article in enumerate(articles):
            if count >= limit:
                break
            text = fetch_full_text(article.url, client)
            if text:
                article.content = truncate(text, settings.max_content_chars)
