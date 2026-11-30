"""Orquestra a análise: notícias -> agrupamento -> ranking -> resumo -> tópicos."""
import logging
from collections import Counter
from datetime import date, timedelta
from typing import List, Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.models.topic import Topic
from app.processors.clustering import (
    build_text, build_vectors, cluster_vectors, representative_index,
)
from app.processors.categorizer import classify
from app.processors.ranking import rank_clusters
from app.repositories.news_repository import NewsRepository
from app.repositories.topic_repository import TopicRepository
from app.services.ai_service import AIService
from app.utils.date_utils import brt_day_bounds_utc, today_brt, utcnow

logger = logging.getLogger(__name__)


class TrendService:
    def __init__(self, ai: Optional[AIService] = None) -> None:
        self.settings = get_settings()
        self.ai = ai or AIService()

    def run_analysis(self, db: Session, day: Optional[date] = None) -> List[Topic]:
        s = self.settings
        day = day or today_brt()
        now = utcnow()

        if day == today_brt():
            since, until, ref_now = now - timedelta(hours=s.collect_window_hours), None, now
        else:  # reanálise de um dia passado: usa o dia civil inteiro (Brasília)
            since, until = brt_day_bounds_utc(day)
            ref_now = until

        news = NewsRepository(db).list_between(since, until)
        topic_repo = TopicRepository(db)
        if not news:
            topic_repo.replace_for_date(day, [])
            return []

        df = pd.DataFrame(
            [
                {
                    "id": n.id, "title": n.title, "content": n.content or "", "source": n.source,
                    "category": n.category, "published_at": n.published_at,
                    "prominence": n.prominence,
                }
                for n in news
            ]
        )
        texts = [build_text(r.title, r.content) for r in df.itertuples()]
        vectors = build_vectors(texts, s.embedding_backend, s.sbert_model)
        clusters = [
            c for c in cluster_vectors(vectors, s.cluster_distance_threshold)
            if len(c) >= s.min_news_per_topic
            and df.iloc[c]["source"].nunique() >= s.min_sources_per_topic
        ]

        weights = {
            "sources": s.weight_sources, "recency": s.weight_recency,
            "volume": s.weight_volume, "relevance": s.weight_relevance,
        }
        ranked = rank_clusters(df, clusters, ref_now, weights, s.recency_half_life_hours)

        rows = []
        for position, item in enumerate(ranked.head(s.top_n_topics).itertuples(), start=1):
            members = clusters[int(item.cluster)]
            rep = representative_index(vectors, members)
            articles = [
                {"title": df.at[i, "title"], "content": df.at[i, "content"], "source": df.at[i, "source"]}
                for i in members
            ]
            rep_pos = members.index(rep)
            title, summary, method = self.ai.summarize(articles, representative=rep_pos)

            # categoria pelo ASSUNTO (palavras-chave); se não identificar, usa a da fonte
            category = classify(articles)
            if category is None:
                categories = [c for c in df.iloc[members]["category"].tolist() if isinstance(c, str) and c]
                category = Counter(categories).most_common(1)[0][0] if categories else None
            rows.append(
                {
                    "rank": position, "title": title, "summary": summary, "category": category,
                    "score": float(item.score), "news_count": int(item.news_count),
                    "sources_count": int(item.sources_count), "summary_method": method,
                    "analyzed_at": now,
                    "news_ids": [int(df.at[i, "id"]) for i in members],
                }
            )

        topic_repo.replace_for_date(day, rows)
        logger.info("Análise de %s: %d tópicos a partir de %d notícias", day, len(rows), len(news))
        return topic_repo.list_by_date(day)

    def get_topics(self, db: Session, day: Optional[date] = None) -> List[Topic]:
        return TopicRepository(db).list_by_date(day or today_brt())
