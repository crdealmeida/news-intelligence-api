"""Coletores de notícias. `collect_source` escolhe o coletor pelo campo `type`."""
from typing import Any, Dict, List

from app.collectors.base import RawArticle, load_sources
from app.core.exceptions import CollectorError


def collect_source(source: Dict[str, Any]) -> List[RawArticle]:
    kind = source.get("type")
    if kind == "rss":
        from app.collectors.rss_collector import collect_rss
        return collect_rss(source)
    if kind == "api":
        from app.collectors.api_collector import collect_api
        return collect_api(source)
    raise CollectorError(f"Tipo de fonte desconhecido: {kind!r} ({source.get('name')})")


__all__ = ["RawArticle", "load_sources", "collect_source"]
