"""Agrupamento de notícias sobre o mesmo acontecimento (scikit-learn)."""
import logging
from typing import List, Sequence

from functools import lru_cache

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.utils.text_utils import tokenize_for_similarity

logger = logging.getLogger(__name__)


def build_text(title: str, content: str = "") -> str:
    """Título pesa mais: aparece duas vezes + início do resumo."""
    return f"{title} {title} {(content or '')[:300]}"


def _tfidf_vectors(texts: Sequence[str]) -> np.ndarray:
    prepared = [tokenize_for_similarity(t) for t in texts]
    vectorizer = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), min_df=1)
    try:
        return vectorizer.fit_transform(prepared).toarray()
    except ValueError:  # vocabulário vazio (textos só com stopwords)
        return np.zeros((len(texts), 1))



@lru_cache(maxsize=1)
def _load_sbert(model_name: str):
    from sentence_transformers import SentenceTransformer  # import tardio: é pesado

    return SentenceTransformer(model_name)


def _sbert_vectors(texts: Sequence[str], model_name: str) -> np.ndarray:
    model = _load_sbert(model_name)
    return np.asarray(model.encode(list(texts), normalize_embeddings=True))


def build_vectors(texts: Sequence[str], backend: str = "tfidf", sbert_model: str = "") -> np.ndarray:
    if backend == "sbert":
        try:
            return _sbert_vectors(texts, sbert_model)
        except Exception:  # biblioteca ausente, sem internet para baixar o modelo etc.
            logger.warning("sentence-transformers indisponível; usando TF-IDF.", exc_info=True)
    return _tfidf_vectors(texts)


def cluster_vectors(vectors: np.ndarray, distance_threshold: float) -> List[List[int]]:
    """Agrupa por similaridade de cosseno (ligação média). Retorna listas de índices."""
    n = len(vectors)
    if n == 0:
        return []
    if n == 1:
        return [[0]]
    model = AgglomerativeClustering(
        n_clusters=None, metric="cosine", linkage="average",
        distance_threshold=distance_threshold,
    )
    labels = model.fit_predict(vectors)
    groups: dict = {}
    for idx, label in enumerate(labels):
        groups.setdefault(int(label), []).append(idx)
    return list(groups.values())


def representative_index(vectors: np.ndarray, members: List[int]) -> int:
    """Índice da matéria mais central do grupo (maior similaridade média ao centróide)."""
    if len(members) == 1:
        return members[0]
    sub = vectors[members]
    centroid = sub.mean(axis=0, keepdims=True)
    sims = cosine_similarity(sub, centroid).ravel()
    return members[int(np.argmax(sims))]
