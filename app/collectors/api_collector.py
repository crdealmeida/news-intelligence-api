"""Coletor genérico de APIs JSON de notícias (ex.: NewsAPI), configurado via sources.json."""
import logging
import os
from typing import Any, Dict, List, Optional

import httpx
from dotenv import load_dotenv

from app.collectors.base import RawArticle
from app.config.settings import BASE_DIR, get_settings
from app.core.exceptions import CollectorError
from app.utils.date_utils import parse_iso, utcnow
from app.utils.text_utils import strip_html

logger = logging.getLogger(__name__)
load_dotenv(BASE_DIR / ".env")


def _dig(data: Any, path: Optional[str]) -> Any:
    """Acessa 'a.b.c' dentro de dicts aninhados."""
    if not path:
        return data
    for key in path.split("."):
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def parse_api_payload(payload: Any, source: Dict[str, Any], max_items: int) -> List[RawArticle]:
    items = _dig(payload, source.get("items_path")) or []
    items = items[:max_items]
    total = max(len(items), 1)
    articles: List[RawArticle] = []
    for idx, item in enumerate(items):
        title = strip_html(str(_dig(item, source.get("title_field", "title")) or ""))
        url = str(_dig(item, source.get("url_field", "url")) or "").strip()
        if not title or not url:
            continue
        content = strip_html(str(_dig(item, source.get("content_field", "description")) or ""))
        published = parse_iso(_dig(item, source.get("date_field", "publishedAt"))) or utcnow()
        articles.append(
            RawArticle(
                title=title, url=url, source=source["name"], category=source.get("category"),
                content=content, published_at=published, prominence=1.0 - idx / total,
            )
        )
    return articles


def collect_api(source: Dict[str, Any], client: Optional[httpx.Client] = None) -> List[RawArticle]:
    settings = get_settings()
    params = dict(source.get("params", {}))
    headers = {"User-Agent": settings.http_user_agent}

    env_name = source.get("api_key_env")
    if env_name:
        key = os.getenv(env_name)
        if not key:
            raise CollectorError(f"Variável {env_name} não definida (fonte '{source['name']}').")
        if source.get("api_key_param"):
            params[source["api_key_param"]] = key
        else:
            headers[source.get("api_key_header", "Authorization")] = f"Bearer {key}"

    own_client = client is None
    client = client or httpx.Client(timeout=settings.http_timeout, follow_redirects=True)
    try:
        response = client.get(source["url"], params=params, headers=headers)
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise CollectorError(f"API '{source['name']}' falhou: {exc}") from exc
    finally:
        if own_client:
            client.close()

    articles = parse_api_payload(payload, source, settings.max_items_per_source)
    logger.info("API %s: %d itens", source["name"], len(articles))
    return articles
