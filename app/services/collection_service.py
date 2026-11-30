"""Orquestra a coleta: fontes -> limpeza -> deduplicação -> banco."""
import logging
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.collectors import collect_source
from app.collectors.base import RawArticle, load_sources
from app.config.settings import get_settings
from app.processors.cleaner import clean_articles
from app.processors.deduplicator import deduplicate
from app.repositories.news_repository import NewsRepository

logger = logging.getLogger(__name__)


class CollectionService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def run(self, db: Session) -> Dict[str, Any]:
        sources = load_sources(self.settings.sources_file)
        collected: List[RawArticle] = []
        errors: List[str] = []

        for source in sources:
            try:
                collected.extend(collect_source(source))
            except Exception as exc:  # uma fonte com problema não derruba as demais
                logger.warning("Fonte '%s' ignorada: %s", source["name"], exc)
                errors.append(f"{source['name']}: {exc}")

        cleaned = clean_articles(
            collected, self.settings.max_content_chars, self.settings.collect_window_hours
        )
        unique = deduplicate(cleaned)

        repo = NewsRepository(db)
        if self.settings.full_text_enabled:
            from app.collectors.web_collector import enrich_with_full_text

            enrich_with_full_text(repo.new_only(unique))
        inserted = repo.add_many(unique)

        stats = {
            "sources_total": len(sources),
            "sources_failed": len(errors),
            "collected": len(collected),
            "after_cleaning": len(unique),
            "inserted": inserted,
            "errors": errors,
        }
        logger.info("Coleta concluída: %s", {k: v for k, v in stats.items() if k != "errors"})
        return stats
