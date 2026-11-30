"""Eliminação de duplicidades antes de gravar."""
from difflib import SequenceMatcher
from typing import Dict, List, Set

from app.collectors.base import RawArticle
from app.utils.text_utils import normalize_text, title_hash


def deduplicate(articles: List[RawArticle], similarity: float = 0.92) -> List[RawArticle]:
    """Remove URLs repetidas, títulos idênticos e títulos quase iguais da MESMA fonte.

    Matérias parecidas de fontes diferentes NÃO são removidas: elas alimentam o
    agrupamento (várias fontes sobre o mesmo fato = assunto mais relevante).
    """
    seen_urls: Set[str] = set()
    seen_hashes: Set[tuple] = set()
    titles_by_source: Dict[str, List[str]] = {}
    unique: List[RawArticle] = []

    for art in articles:
        key = (art.source, title_hash(art.title))
        norm = normalize_text(art.title)
        if art.url in seen_urls or key in seen_hashes:
            continue
        near_duplicate = any(
            SequenceMatcher(None, norm, other).ratio() >= similarity
            for other in titles_by_source.get(art.source, [])
        )
        if near_duplicate:
            continue
        seen_urls.add(art.url)
        seen_hashes.add(key)
        titles_by_source.setdefault(art.source, []).append(norm)
        unique.append(art)
    return unique
