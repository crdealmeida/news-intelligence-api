"""Pontuação dos grupos de notícias (trend topics) com pandas."""
from datetime import datetime
from typing import List

import numpy as np
import pandas as pd


def rank_clusters(
    df: pd.DataFrame,
    clusters: List[List[int]],
    now: datetime,
    weights: dict,
    half_life_hours: float = 12.0,
) -> pd.DataFrame:
    """Calcula o score (0-100) de cada grupo.

    `df` precisa das colunas: source, published_at, prominence (uma linha por notícia).
    `clusters` é a lista de listas de posições (iloc) de `df`.
    `weights`: chaves sources, recency, volume, relevance (somando 1.0).

    Componentes (0-1):
      sources   -> fontes distintas do grupo / fontes distintas no conjunto (mínimo 3)
      recency   -> média entre a notícia mais recente e a média do grupo (meia-vida)
      volume    -> log(nº de matérias) / log(maior grupo, mínimo 5)
      relevance -> destaque médio nos feeds (topo do feed = 1)
    """
    if not clusters:
        return pd.DataFrame(
            columns=["cluster", "news_count", "sources_count", "recency", "relevance", "score"]
        )

    total_sources = max(df["source"].nunique(), 3)  # piso evita inflar o score em amostras pequenas
    age_hours = (now - df["published_at"]).dt.total_seconds().clip(lower=0) / 3600.0
    freshness = np.power(0.5, age_hours / max(half_life_hours, 0.1))

    rows = []
    for cid, members in enumerate(clusters):
        part = df.iloc[members]
        fresh = freshness.iloc[members]
        rows.append(
            {
                "cluster": cid,
                "news_count": len(members),
                "sources_count": int(part["source"].nunique()),
                "recency": float(0.5 * fresh.max() + 0.5 * fresh.mean()),
                "relevance": float(part["prominence"].mean()),
            }
        )
    out = pd.DataFrame(rows)

    sources_norm = (out["sources_count"] / total_sources).clip(upper=1.0)
    volume_norm = np.log1p(out["news_count"]) / np.log1p(max(out["news_count"].max(), 5))

    out["score"] = 100.0 * (
        weights["sources"] * sources_norm
        + weights["recency"] * out["recency"]
        + weights["volume"] * volume_norm
        + weights["relevance"] * out["relevance"]
    )
    out["score"] = out["score"].round(1)
    return out.sort_values(["score", "news_count"], ascending=False).reset_index(drop=True)
