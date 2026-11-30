"""Limpeza e padronização das notícias coletadas."""
from datetime import timedelta
from typing import List
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.collectors.base import RawArticle
from app.utils.date_utils import utcnow
from app.utils.text_utils import strip_html, strip_photo_credits, truncate

_TRACKING_PREFIXES = ("utm_", "fbclid", "gclid", "ref", "cmpid", "origem", "at_")


def normalize_url(url: str) -> str:
    """Remove fragmento e parâmetros de rastreamento para comparar URLs."""
    url = url.strip()
    if "*http" in url:  # redirecionadores (ex.: redir.folha.com.br/.../*https://destino)
        url = url.split("*", 1)[1]
    parts = urlparse(url)
    query = [(k, v) for k, v in parse_qsl(parts.query) if not k.lower().startswith(_TRACKING_PREFIXES)]
    return urlunparse((parts.scheme, parts.netloc.lower(), parts.path, parts.params, urlencode(query), ""))


def clean_articles(
    articles: List[RawArticle], max_content_chars: int = 2000, window_hours: int = 24
) -> List[RawArticle]:
    """Higieniza texto, normaliza URL e descarta itens inválidos ou fora da janela."""
    now = utcnow()
    limit = now - timedelta(hours=window_hours)
    cleaned: List[RawArticle] = []
    for art in articles:
        title = strip_html(art.title)
        if len(title) < 10 or not art.url.startswith(("http://", "https://")):
            continue
        published = art.published_at or now
        if published > now + timedelta(hours=1):  # data no futuro = feed com data errada
            published = now
        if published < limit:
            continue
        cleaned.append(
            RawArticle(
                title=title,
                url=normalize_url(art.url),
                source=art.source.strip(),
                category=art.category,
                content=truncate(strip_photo_credits(strip_html(art.content or "")), max_content_chars),
                published_at=published,
                prominence=art.prominence,
            )
        )
    return cleaned
